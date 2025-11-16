import os
import uuid
import ffmpeg
import tempfile

from worker.src.dto.task import TaskCompressParamsDTO, TaskConvertParamsDTO, TaskCuttingParamsDTO, TaskJoiningParamsDTO, TaskDTO, TaskSubtitlesParamsDTO
from typing import Callable
from worker.src.usecase.service import format_srt_time, transcode, check_video_type
from worker.src.usecase.utils import record_bytes_to_file
from worker.src.const.const import allowed_video_formats


class WorkerUseCase:

    def execute(self, *, video_bytes: bytes, task: TaskDTO) -> bytes:
        _, video_format = check_video_type(video_bytes=video_bytes)
        
        tmpdir = tempfile.mkdtemp(prefix="worker-")

        try:
            input_path = record_bytes_to_file(b=video_bytes, tmpdir=tmpdir, video_format=video_format)

            handler = self._take_video_handler_by_task(task=task)
            output_path: str = handler(input_filepath=input_path, task=task.task, workdir=tmpdir, video_format=video_format)

            with open(output_path, "rb") as out:
                res = out.read()
                return res

        except Exception as err:
            raise RuntimeError(f"execute usecasse func error: {err}") from err


    def _subtitles(self, *, input_filepath: str, task: TaskSubtitlesParamsDTO, workdir: str, video_format: str) -> str:
        out_path = os.path.join(workdir, f"{uuid.uuid4().hex}.{video_format}")

        """
        SRT-file for subtitle in format:
        1
        00:00:00,100 --> 00:00:01,000
        First subtitle

        ...

        """
        subtitle_path = os.path.join(workdir, f"{uuid.uuid4().hex}.srt")

        try:
            with open(subtitle_path, "w", encoding="utf-8") as srt:
                for idx, line in enumerate(task.lines, start=1):
                    start_ts = format_srt_time(line.start)
                    end_ts = format_srt_time(line.end)
                    srt.write(f"{idx}\n{start_ts} --> {end_ts}\n{line.text}\n\n")

            in_vid = ffmpeg.input(input_filepath)
            in_sub = ffmpeg.input(subtitle_path)

            (
                ffmpeg
                .output(in_vid, in_sub, out_path, vcodec="copy", acodec="copy", scodec="mov_text")
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )

            return out_path

        except ffmpeg.Error as e:
            if os.path.exists(out_path):
                os.remove(out_path)

            stderr = getattr(e, "stderr", None)
            msg = stderr.decode(errors="ignore") if stderr else str(e)
            raise RuntimeError(f"ffmpeg subtitles failed: {msg}") from e
        finally:
            if os.path.exists(subtitle_path):
                os.remove(subtitle_path)



    def _join(self, *, input_filepath: str, task: TaskJoiningParamsDTO, workdir: str, video_format: str) -> str:
        out_path = os.path.join(workdir, f"{uuid.uuid4().hex}.{video_format}")

        _, fmt = check_video_type(video_bytes=task.video_bytes)
        path_b = record_bytes_to_file(b=task.video_bytes, tmpdir=workdir, video_format=fmt)

        probe_a = ffmpeg.probe(input_filepath)
        target_width = int(next(s for s in probe_a["streams"] if s["codec_type"] == "video")["width"])

        tmp_a = os.path.join(workdir, f"{uuid.uuid4().hex}_norm.mp4")
        tmp_b = os.path.join(workdir, f"{uuid.uuid4().hex}_norm.mp4")

        try:
            transcode(src=input_filepath, destination=tmp_a, target=target_width)
            transcode(src=path_b, destination=tmp_b, target=target_width)

            in1 = ffmpeg.input(tmp_a)
            in2 = ffmpeg.input(tmp_b)
            v1, a1 = in1.video, in1.audio
            v2, a2 = in2.video, in2.audio

            concat_node = ffmpeg.concat(v1, a1, v2, a2, v=1, a=1).node
            video_out, audio_out = concat_node[0], concat_node[1]

            (
            ffmpeg.output(video_out, audio_out, out_path, vcodec="libx264", acodec="aac")
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
            )
            return out_path

        except ffmpeg.Error as e:
            if os.path.exists(out_path):
                os.remove(out_path)

            stderr = getattr(e, "stderr", None)
            msg = stderr.decode(errors="ignore") if stderr else str(e)
            raise RuntimeError(f"ffmpeg subtitles failed: {msg}") from e
        
        finally:
            for f in [tmp_a, tmp_b, path_b]:
                if os.path.exists(f):
                    os.remove(f)
    
    def _take_video_handler_by_task(self, *, task: TaskDTO) -> Callable:
        handlers: dict[type, Callable] = {
            TaskCuttingParamsDTO: (self._cut),
            TaskJoiningParamsDTO: (self._join),
            TaskSubtitlesParamsDTO: (self._subtitles),
            TaskConvertParamsDTO: (self._convertation),
            TaskCompressParamsDTO: (self._compress),
        }

        func = handlers[type(task.task)]
        return func


    def _convertation(self, *, input_filepath: str, task: TaskConvertParamsDTO, workdir: str, video_format: str) -> str:
        if task.to_fmt not in allowed_video_formats:
            raise ValueError(f"{task.to_fmt} not allowed in FFMPEG")

        out_filename = f"{uuid.uuid4().hex}.{task.to_fmt}"
        output_path = os.path.join(workdir, out_filename)

        try:
            (
                ffmpeg
                .input(input_filepath)
                .output(output_path, format=task.to_fmt)
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )
            return output_path
        
        except ffmpeg.Error as e:
            if os.path.exists(output_path):
                os.remove(output_path)

            stderr = getattr(e, "stderr", None)
            msg = stderr.decode(errors="ignore") if stderr else str(e)
            raise RuntimeError(f"ffmpeg subtitles failed: {msg}") from e
    
    def _cut(self, *, input_filepath: str, task: TaskCuttingParamsDTO, workdir: str, video_format: str) -> str:
        out_name = f"{uuid.uuid4().hex}.{video_format}"
        output_path = os.path.join(workdir, out_name)

        try:
            """
            "setpts", "PTS-STARTPTS" to reset timecodes so that the trimmed video starts at 0
            vcodec="libx264", acodec="aac" recoding is mandatory when using filters.
            """
            (
                ffmpeg
                .input(input_filepath)
                .filter_("trim", start=task.cut_from, end=task.cut_to)
                .filter_("setpts", "PTS-STARTPTS") 
                .output(output_path, vcodec="libx264", acodec="aac") 

                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )
            return output_path
        
        except ffmpeg.Error as e:
            if os.path.exists(output_path):
                os.remove(output_path)

            stderr = getattr(e, "stderr", None)
            msg = stderr.decode(errors="ignore") if stderr else str(e)
            raise RuntimeError(f"ffmpeg subtitles failed: {msg}") from e
        
    
    def _compress(self, *, input_filepath: str, task: TaskCompressParamsDTO, workdir: str, video_format: str) -> str:
        out_name = f"{uuid.uuid4().hex}.{video_format}"
        output_path = os.path.join(workdir, out_name)

        try:
            (
                ffmpeg
                .input(input_filepath)
                .output(
                    output_path,
                    vcodec="libx264",
                    acodec="aac",
                    crf=task.crf if task.crf is not None else 23,
                    preset=task.preset.value if task.preset else "medium",
                    **({"b:v": task.bitrate} if task.bitrate else {})
                )
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )
            return output_path

        except ffmpeg.Error as e:
            if os.path.exists(output_path):
                os.remove(output_path)

            stderr = getattr(e, "stderr", None)
            msg = stderr.decode(errors="ignore") if stderr else str(e)
            raise RuntimeError(f"ffmpeg subtitles failed: {msg}") from e

