import os
import shutil
import tempfile
import uuid
from collections.abc import Callable

from common.domain import enums
from common.domain.enums import VideoFormat

from worker.domain.dto.task_v1 import (
    TaskCompressParamsDTO,
    TaskConvertParamsDTO,
    TaskCuttingParamsDTO,
    TaskJoiningParamsDTO,
    TaskParams,
    TaskSubtitlesParamsDTO,
)
from worker.infrastructure.video_processor_v1 import operations
from worker.infrastructure.video_processor_v1.const import (
    DEFAULT_ACODEC,
    DEFAULT_VCODEC,
    allowed_acodec_to_vcodec,
    allowed_vcodec,
)
from worker.infrastructure.video_processor_v1.dto.video import AudioParams, VideoParams
from worker.infrastructure.video_processor_v1.file_service import record_bytes_to_file
from worker.infrastructure.video_processor_v1.probe import (
    get_audio_params,
    get_video_params,
)
from worker.infrastructure.video_processor_v1.tools.audio_silence import (
    impose_silence_audio_with_ffmpeg,
)
from worker.infrastructure.video_processor_v1.utils import get_video_type
from worker.infrastructure.video_processor_v2.ffmpeg_helpers import get_video_info


class VideoProcessorFFmpegV1:
    def __init__(self, *, path_prefix: str = "worker-") -> None:
        self.path_prefix = path_prefix

    def process(
        self, video_bytes: bytes, task: TaskParams, task_type: enums.TaskType
    ) -> bytes:
        video_format = get_video_type(video_bytes=video_bytes)

        tmpdir = tempfile.mkdtemp(self.path_prefix)

        input_path = record_bytes_to_file(
            b=video_bytes, tmpdir=tmpdir, video_format=video_format
        )
        vp = get_video_params(video_path=input_path)
        vp.video_format = video_format
        ap = get_audio_params(video_path=input_path)

        handler = self._take_video_handler_by_task(task_type=task_type)
        output_path: str = handler(
            input_filepath=input_path,
            task=task,
            workdir=tmpdir,
            target_video_params=vp,
            target_audio_params=ap,
        )

        try:
            with open(output_path, "rb") as out:
                content: bytes = out.read()
        except OSError as e:
            raise FileNotFoundError(f"read output file error: {e}") from e

        finally:
            try:
                shutil.rmtree(tmpdir)
            except OSError as e:
                raise OSError("Deleting directory error") from e

        return content

    def _take_video_handler_by_task(
        self, *, task_type: enums.TaskType
    ) -> Callable[..., str]:
        match task_type:
            case enums.TaskType.VIDEO_CUTTING:
                return self._cut
            case enums.TaskType.VIDEO_JOINING:
                return self._join
            case enums.TaskType.SUBTITLING:
                return self._subtitles
            case enums.TaskType.CONVERTATION:
                return self._conversion
            case enums.TaskType.COMPRESSION:
                return self._compress
            case _:
                raise ValueError(f"Unsupported task type: {task_type}")

    def _subtitles(
        self,
        *,
        input_filepath: str,
        task: TaskSubtitlesParamsDTO,
        workdir: str,
        target_video_params: VideoParams,
        target_audio_params: AudioParams | None,
    ) -> str:
        """
        mkv - unique container that ONLY supports subtitles
        """
        out_path = os.path.join(workdir, f"{uuid.uuid4().hex}.mkv")
        subtitle_path = os.path.join(workdir, f"{uuid.uuid4().hex}.ass")

        res = operations.subtitling_video(
            subtitle_path=subtitle_path,
            task=task,
            input_filepath=input_filepath,
            out_path=out_path,
            video_params=target_video_params,
        )
        return res

    def _conversion(
        self,
        *,
        input_filepath: str,
        task: TaskConvertParamsDTO,
        workdir: str,
        target_video_params: VideoParams,
        target_audio_params: AudioParams | None,
    ) -> str:
        if task.to_fmt not in (v.value for v in VideoFormat):
            raise ValueError(f"{task.to_fmt} not allowed in FFmpeg")

        out_filename = f"{uuid.uuid4().hex}.{task.to_fmt}"
        output_path = os.path.join(workdir, out_filename)
        res = operations.conversion_video(
            input_filepath=input_filepath, output_path=output_path, to_fmt=task.to_fmt
        )
        return res

    def _cut(
        self,
        *,
        input_filepath: str,
        task: TaskCuttingParamsDTO,
        workdir: str,
        target_video_params: VideoParams,
        target_audio_params: AudioParams | None,
    ) -> str:
        out_name = f"{uuid.uuid4().hex}.{target_video_params.video_format}"
        output_path = os.path.join(workdir, out_name)

        res = operations.cutting_video(
            input_filepath=input_filepath,
            output_path=output_path,
            video_params=target_video_params,
            audio_params=target_audio_params,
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
        target_video_params: VideoParams,
        target_audio_params: AudioParams | None,
    ) -> str:
        out_name = f"{uuid.uuid4().hex}.{target_video_params.video_format}"
        output_path = os.path.join(workdir, out_name)

        res = operations.compressing_video(
            input_filepath=input_filepath,
            output_path=output_path,
            compress_level=task.compress_level,
            video_params=target_video_params,
            audio_params=target_audio_params,
        )
        return res

    def _join(
        self,
        *,
        input_filepath: str,
        task: TaskJoiningParamsDTO,
        workdir: str,
        target_video_params: VideoParams,
        target_audio_params: AudioParams | None,
    ) -> str:
        def ensure_audio(*, audio_params: AudioParams | None) -> AudioParams:
            if audio_params is None or not isinstance(audio_params.acodec, str):
                raise ValueError("Audio stream is required for joining videos")
            return audio_params

        if target_audio_params is None or not isinstance(
            target_audio_params.acodec, str
        ):
            output_path = (
                f"{uuid.uuid4().hex}_output_path.{target_video_params.video_format}"
            )
            video_info = get_video_info(input_path=input_filepath)
            input_filepath = impose_silence_audio_with_ffmpeg(
                input_filepath=input_filepath,
                workdir=workdir,
                output_path=output_path,
                video_params=video_info,
            )
        target_video_params = get_video_params(video_path=input_filepath)
        target_audio_params = get_audio_params(video_path=input_filepath)
        target_audio_params = ensure_audio(audio_params=target_audio_params)

        # Change to a supported vcodec if video/audio has an unsupported codec.
        if (
            target_video_params.vcodec not in allowed_vcodec
            or target_audio_params.acodec
            not in allowed_acodec_to_vcodec.get(target_video_params.vcodec, set())
        ):
            target_vp = target_video_params
            target_ap = target_audio_params

            target_vp.vcodec = DEFAULT_VCODEC
            target_ap.acodec = DEFAULT_ACODEC
            input_filepath = operations.transcode_once(
                tmp_in=input_filepath,
                workdir=workdir,
                current_vp=target_video_params,
                current_ap=target_audio_params,
                target_vp=target_vp,
                target_ap=target_ap,
            )
            target_video_params = get_video_params(video_path=input_filepath)
            target_audio_params = get_audio_params(video_path=input_filepath)
            target_audio_params = ensure_audio(audio_params=target_audio_params)

        normalized_input = False
        task.videos = sorted(task.videos, key=lambda x: (x.order, x.timestamp))
        for video_bytes in task.videos:
            tmp_in = os.path.join(
                workdir,
                f"{uuid.uuid4().hex}.tmp.{target_video_params.video_format}",
            )

            try:
                with open(tmp_in, "wb") as file:
                    file.write(video_bytes.video_bytes)
            except Exception as err:
                raise FileNotFoundError(f"write bytes into file {err=}") from err
            current_video_params = get_video_params(video_path=tmp_in)
            current_audio_params = get_audio_params(video_path=tmp_in)

            current_video_info = get_video_info(input_path=tmp_in)
            if not current_audio_params or not isinstance(
                current_audio_params.acodec, str
            ):
                output_path = (
                    f"{uuid.uuid4().hex}_output_path.{target_video_params.video_format}"
                )
                tmp_in = impose_silence_audio_with_ffmpeg(
                    input_filepath=tmp_in,
                    workdir=workdir,
                    output_path=output_path,
                    video_params=current_video_info,
                )
                current_video_params = get_video_params(video_path=tmp_in)
                current_audio_params = get_audio_params(video_path=tmp_in)
                current_audio_params = ensure_audio(audio_params=current_audio_params)

            needs_transcode = (
                current_video_params != target_video_params
                or current_audio_params != target_audio_params
            )

            if needs_transcode and not normalized_input:
                if task.save_quality:
                    input_filepath = operations.transcode_twice(
                        tmp_in=input_filepath,
                        workdir=workdir,
                        current_vp=target_video_params,
                        target_vp=target_video_params,
                        current_ap=target_audio_params,
                        target_ap=target_audio_params,
                    )
                else:
                    input_filepath = operations.transcode_once(
                        tmp_in=input_filepath,
                        workdir=workdir,
                        current_vp=target_video_params,
                        target_vp=target_video_params,
                        current_ap=target_audio_params,
                        target_ap=target_audio_params,
                    )
                target_video_params = get_video_params(video_path=input_filepath)
                target_audio_params = get_audio_params(video_path=input_filepath)
                target_audio_params = ensure_audio(audio_params=target_audio_params)
                normalized_input = True

            if needs_transcode:
                if task.save_quality:
                    tmp_in = operations.transcode_twice(
                        tmp_in=tmp_in,
                        workdir=workdir,
                        current_vp=current_video_params,
                        target_vp=target_video_params,
                        current_ap=current_audio_params,
                        target_ap=target_audio_params,
                    )
                else:
                    tmp_in = operations.transcode_once(
                        tmp_in=tmp_in,
                        workdir=workdir,
                        current_vp=current_video_params,
                        target_vp=target_video_params,
                        current_ap=current_audio_params,
                        target_ap=target_audio_params,
                    )
                current_video_params = get_video_params(video_path=tmp_in)
                current_audio_params = get_audio_params(video_path=tmp_in)
                current_audio_params = ensure_audio(audio_params=current_audio_params)

            demuxer_list = os.path.join(workdir, f"{uuid.uuid4().hex}-txt-list.txt")
            with open(demuxer_list, "w") as f:
                f.write(f"file '{input_filepath}'\n")
                f.write(f"file '{tmp_in}'\n")
            output = os.path.join(
                workdir,
                f"{uuid.uuid4().hex}.{target_video_params.video_format}",
            )
            try:
                operations.join_video_demuxer(
                    demuxer_list=demuxer_list,
                    output=output,
                )
            except Exception as e:
                stderr = getattr(e, "stderr", None)
                msg = stderr.decode(errors="ignore") if stderr else str(e)
                raise RuntimeError(f"ffmpeg subtitles failed: {msg}") from e
            os.replace(output, input_filepath)
        return input_filepath
