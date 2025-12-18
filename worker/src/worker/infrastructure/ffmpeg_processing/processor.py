import os
import shutil
import tempfile
import uuid
from collections.abc import Callable

from worker.src.worker.domain.dto.task import (
    TaskCompressParamsDTO,
    TaskConvertParamsDTO,
    TaskCuttingParamsDTO,
    TaskDTO,
    TaskJoiningParamsDTO,
    TaskSubtitlesParamsDTO,
)
from worker.src.worker.domain.dto.video import AudioParams, VideoParamsDTO
from worker.src.worker.domain.enum.task import TaskType, VideoFormat
from worker.src.worker.infrastructure.ffmpeg_processing.const import (
    DEFAULT_ACODEC,
    DEFAULT_VCODEC,
    allowed_acodec_to_vcodec,
    allowed_vcodec,
)
from worker.src.worker.infrastructure.ffmpeg_processing.operations.audio_silence import (
    impose_silence_audio_with_ffmpeg,
)
from worker.src.worker.infrastructure.ffmpeg_processing.operations.compress import (
    compressing_video,
)
from worker.src.worker.infrastructure.ffmpeg_processing.operations.convertation import (
    convertating_video,
)
from worker.src.worker.infrastructure.ffmpeg_processing.operations.cut import (
    cutting_video,
)
from worker.src.worker.infrastructure.ffmpeg_processing.operations.join import (
    join_video_demuxer,
)
from worker.src.worker.infrastructure.ffmpeg_processing.operations.subtitles import (
    subtitling_video,
)
from worker.src.worker.infrastructure.ffmpeg_processing.operations.transcode import (
    transcode_once,
    transcode_twice,
)
from worker.src.worker.infrastructure.ffmpeg_processing.probe import get_video_params
from worker.src.worker.infrastructure.file_service import record_bytes_to_file
from worker.src.worker.infrastructure.interface import VideoProcess
from worker.src.worker.infrastructure.utils import get_video_type


class FfmpegProcessor(VideoProcess):
    def process(self, video_bytes: bytes, task: TaskDTO, task_type: TaskType) -> bytes:
        _, video_format = get_video_type(video_bytes=video_bytes)

        tmpdir = tempfile.mkdtemp(prefix="worker-")

        try:
            input_path = record_bytes_to_file(
                b=video_bytes, tmpdir=tmpdir, video_format=video_format
            )
            vp = get_video_params(video_path=input_path)
            vp.video_params.video_format = video_format

            handler = self._take_video_handler_by_task(task_type=task_type)
            output_path: str = handler(
                input_filepath=input_path,
                task=task.task,
                workdir=tmpdir,
                video_params=vp,
            )

            with open(output_path, "rb") as out:
                b: bytes = out.read()
                return b

        except Exception as err:
            raise RuntimeError(f"execute usecasse func error: {err}") from err
        finally:
            try:
                shutil.rmtree(tmpdir)
            except OSError as e:
                raise OSError("Deleting directory error") from e

    def _subtitles(
        self,
        *,
        input_filepath: str,
        task: TaskSubtitlesParamsDTO,
        workdir: str,
        video_params: VideoParamsDTO,
    ) -> str:
        out_path = os.path.join(
            workdir, f"{uuid.uuid4().hex}.{video_params.video_params.video_format}"
        )
        subtitle_path = os.path.join(workdir, f"{uuid.uuid4().hex}.srt")

        res = subtitling_video(
            subtitle_path=subtitle_path,
            srt_bytes=task.srt_bytes,
            input_filepath=input_filepath,
            out_path=out_path,
        )
        return res

    def _take_video_handler_by_task(self, *, task_type: TaskType) -> Callable[..., str]:
        handlers: dict[str, Callable[..., str]] = {
            TaskType.VIDEO_CUTTING.value: (self._cut),
            TaskType.VIDEO_JOINING.value: (self._join),
            TaskType.SUBTITLING.value: (self._subtitles),
            TaskType.CONVERTATION.value: (self._convertation),
            TaskType.COMPRESSION.value: (self._compress),
        }

        func = handlers[task_type.value]
        return func

    def _convertation(
        self,
        *,
        input_filepath: str,
        task: TaskConvertParamsDTO,
        workdir: str,
        video_params: VideoParamsDTO,
    ) -> str:
        if task.to_fmt not in VideoFormat.__members__.values():
            raise ValueError(f"{task.to_fmt} not allowed in FFMPEG")

        out_filename = f"{uuid.uuid4().hex}.{task.to_fmt}"
        output_path = os.path.join(workdir, out_filename)
        res = convertating_video(
            input_filepath=input_filepath, output_path=output_path, to_fmt=task.to_fmt
        )
        return res

    def _cut(
        self,
        *,
        input_filepath: str,
        task: TaskCuttingParamsDTO,
        workdir: str,
        video_params: VideoParamsDTO,
    ) -> str:
        out_name = f"{uuid.uuid4().hex}.{video_params.video_params.video_format}"
        output_path = os.path.join(workdir, out_name)

        res = cutting_video(
            input_filepath=input_filepath,
            output_path=output_path,
            video_params=video_params,
            start_time=task.start_time,
            end_time=task.end_time,
        )

        return res

    def _compress(
        self,
        *,
        input_filepath: str,
        task: TaskCompressParamsDTO,
        workdir: str,
        video_params: VideoParamsDTO,
    ) -> str:
        out_name = f"{uuid.uuid4().hex}.{video_params.video_params.video_format}"
        output_path = os.path.join(workdir, out_name)

        res = compressing_video(
            input_filepath=input_filepath,
            output_path=output_path,
            compress_level=task.compress_level,
            video_params=video_params,
        )
        return res

    def _join(
        self,
        *,
        input_filepath: str,
        task: TaskJoiningParamsDTO,
        workdir: str,
        video_params: VideoParamsDTO,
    ) -> str:
        assert isinstance(video_params.audio_params, AudioParams)
        assert isinstance(video_params.audio_params.acodec, str)
        if (
            not isinstance(video_params.audio_params.acodec, str)
            or video_params.audio_params is None
        ):
            input_filepath = impose_silence_audio_with_ffmpeg(
                input_filepath=input_filepath,
                workdir=workdir,
                video_params=video_params,
            )
            video_params = get_video_params(video_path=input_filepath)

        "Change on new supporter vcodec if video or audio has old codec"
        if (
            video_params.video_params.vcodec not in allowed_vcodec
            or video_params.audio_params.acodec
            in allowed_acodec_to_vcodec.get(video_params.video_params.vcodec, set())
        ):
            target_vp = video_params
            target_vp = video_params

            assert isinstance(target_vp.audio_params, AudioParams)
            assert isinstance(target_vp.audio_params.acodec, str)

            target_vp.video_params.vcodec = DEFAULT_VCODEC
            target_vp.audio_params.acodec = DEFAULT_ACODEC
            input_filepath = transcode_once(
                tmp_in=input_filepath,
                workdir=workdir,
                current_vp=video_params,
                target_vp=target_vp,
            )
            video_params = get_video_params(video_path=input_filepath)

        task.videos = sorted(task.videos, key=lambda x: x.order)
        for video_bytes in task.videos:
            tmp_in = os.path.join(
                workdir,
                f"{uuid.uuid4().hex}.tmp.{video_params.video_params.video_format}",
            )

            try:
                with open(tmp_in, "wb") as file:
                    file.write(video_bytes.video_bytes)
            except Exception as err:
                raise FileNotFoundError(f"write bytes into file {err=}") from err
            file_info = get_video_params(video_path=tmp_in)

            assert isinstance(file_info.audio_params, AudioParams)
            assert isinstance(file_info.audio_params.acodec, str)
            if (
                not isinstance(file_info.audio_params.acodec, str)
                or not file_info.audio_params
            ):
                tmp_in = impose_silence_audio_with_ffmpeg(
                    input_filepath=tmp_in, workdir=workdir, video_params=video_params
                )
                file_info = get_video_params(video_path=tmp_in)
            if (
                file_info.video_params != video_params.video_params
                or file_info.audio_params != video_params.audio_params
            ):
                if task.save_quality:
                    tmp_in = transcode_twice(
                        tmp_in=tmp_in,
                        workdir=workdir,
                        current_vp=file_info,
                        target_vp=video_params,
                    )
                else:
                    tmp_in = transcode_once(
                        tmp_in=tmp_in,
                        workdir=workdir,
                        current_vp=file_info,
                        target_vp=video_params,
                    )
                file_info = get_video_params(video_path=tmp_in)

            try:
                demuxer_list = os.path.join(workdir, f"{uuid.uuid4().hex}-txt-list.txt")
                with open(demuxer_list, "w") as f:
                    f.write(f"file '{input_filepath}'\n")
                    f.write(f"file '{tmp_in}'\n")
                output = os.path.join(
                    workdir,
                    f"{uuid.uuid4().hex}.{video_params.video_params.video_format}",
                )
                join_video_demuxer(demuxer_list=demuxer_list, output=output)
                os.replace(output, input_filepath)

            except Exception as e:
                stderr = getattr(e, "stderr", None)
                msg = stderr.decode(errors="ignore") if stderr else str(e)
                raise RuntimeError(f"ffmpeg subtitles failed: {msg}") from e
        return input_filepath
