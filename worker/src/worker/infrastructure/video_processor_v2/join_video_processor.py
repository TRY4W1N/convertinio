import os
from fractions import Fraction

import ffmpeg
from logs import get_logger

from worker.infrastructure.video_processor_v1.tools.audio_silence import (
    impose_silence_audio_with_ffmpeg,
)
from worker.infrastructure.video_processor_v2.dto.video import (
    AudioStreamInfo,
    VideoInfo,
    VideoStreamInfo,
)
from worker.infrastructure.video_processor_v2.processor import (
    _get_video_info,
    _get_video_type,
)

logger = get_logger()


class JoinOperationProcessor:
    def prepare_videos_for_concat(
        self, main_video_path: str, join_video_path: str, tmpdir: str
    ) -> tuple[str, str]:
        logger.info("Preparing videos for concat")

        main_file_info = _get_video_info(input_path=main_video_path)
        join_file_info = _get_video_info(input_path=join_video_path)

        video_format = _get_video_type(input_path=main_video_path)
        output = os.path.join(tmpdir, f"silent-impose.{video_format.value}")

        if (
            main_file_info.audio_stream is not None
            and join_file_info.audio_stream is None
        ):
            result = impose_silence_audio_with_ffmpeg(
                input_filepath=join_video_path,
                workdir=tmpdir,
                output_path=output,
                video_params=join_file_info,
            )
            os.replace(result, join_video_path)
            join_file_info = _get_video_info(input_path=join_video_path)

        elif (
            main_file_info.audio_stream is None
            and join_file_info.audio_stream is not None
        ):
            result = impose_silence_audio_with_ffmpeg(
                input_filepath=main_video_path,
                workdir=tmpdir,
                output_path=output,
                video_params=main_file_info,
            )
            os.replace(result, main_video_path)
            main_file_info = _get_video_info(input_path=main_video_path)

        target_params = _build_target_from_two(main_file_info, join_file_info)
        main_equal_target = _compare_target_with_current(
            current_params=main_file_info,
            target_params=target_params,
        )
        if not main_equal_target:
            out = os.path.join(tmpdir, f"new_main_input.{main_file_info.video_format}")
            main_video_path = self._transcode(
                input_path=main_video_path,
                output_path=out,
                target=target_params,
            )

        join_qual_target = _compare_target_with_current(
            current_params=join_file_info,
            target_params=target_params,
        )
        if not join_qual_target:
            out = os.path.join(tmpdir, f"new_join_input.{join_file_info.video_format}")
            join_video_path = self._transcode(
                input_path=join_video_path,
                output_path=out,
                target=target_params,
            )

        return (main_video_path, join_video_path)

    def concat(
        self,
        main_file_path: str,
        main_file_info: VideoInfo,
        join_video_path: str,
        join_video_info: VideoInfo,
        output: str,
    ) -> str:
        main_input = ffmpeg.input(main_file_path)
        join_input = ffmpeg.input(join_video_path)

        if (
            main_file_info.video_stream is None
            or main_file_info.video_stream.width is None
            or main_file_info.video_stream.height is None
        ):
            raise RuntimeError("Missing main video stream size for concat")

        main_video = (
            main_input.video.filter("setpts", "PTS-STARTPTS")
            .filter(
                "scale",
                main_file_info.video_stream.width,
                main_file_info.video_stream.height,
            )
            .filter("format", main_file_info.video_stream.pix_fmt)
        )

        if (
            join_video_info.video_stream is None
            or join_video_info.video_stream.width is None
            or join_video_info.video_stream.height is None
        ):
            raise RuntimeError("Missing join video stream size for concat")

        join_video = (
            join_input.video.filter("setpts", "PTS-STARTPTS")
            .filter(
                "scale",
                join_video_info.video_stream.width,
                join_video_info.video_stream.height,
            )
            .filter("format", join_video_info.video_stream.pix_fmt)
        )

        pix_fmt = "yuv420p"

        def _safe_fps(v: float | None = None) -> float | None:
            try:
                return float(v) if v is not None else None
            except Exception:
                return None

        target_fps = (
            _safe_fps(main_file_info.video_stream.fps)
            or _safe_fps(join_video_info.video_stream.fps)
            or 60.0
        )
        main_video = main_video.filter("fps", str(target_fps))
        join_video = join_video.filter("fps", str(target_fps))

        if main_file_info.audio_stream and join_video_info.audio_stream:
            main_audio = main_input.audio.filter("asetpts", "PTS-STARTPTS")

            join_audio = join_input.audio.filter("asetpts", "PTS-STARTPTS")

            concat_node = ffmpeg.concat(
                main_video, main_audio, join_video, join_audio, v=1, a=1, n=2
            )

            stmt = concat_node.output(
                output,
                vcodec="libx264",
                acodec="aac",
                pix_fmt=pix_fmt,
                crf=18,
                audio_bitrate="192k",
            ).overwrite_output()

            try:
                stmt.run(capture_stdout=True, capture_stderr=True)
            except ffmpeg.Error as e:
                stderr = getattr(e, "stderr", None)
                msg = stderr.decode(errors="ignore") if stderr else str(e)
                raise RuntimeError(f"Join ffmpeg failed: {msg}") from e

        elif not main_file_info.audio_stream and not join_video_info.audio_stream:
            out_video = ffmpeg.filter(
                [main_video, join_video],
                "concat",
                n=2,
                v=1,
                a=0,
            )

            stmt = ffmpeg.output(
                out_video,
                output,
                vcodec="libx264",
                crf=18,
                pix_fmt=pix_fmt,
            ).overwrite_output()

            try:
                stmt.run(capture_stdout=True, capture_stderr=True)
            except ffmpeg.Error as e:
                stderr = getattr(e, "stderr", None)
                msg = stderr.decode(errors="ignore") if stderr else str(e)
                raise RuntimeError(f"Join ffmpeg failed: {msg}") from e
        else:
            raise RuntimeError(
                "Both videos must have audio or both must be silent for concat"
            )
        return output

    def _transcode(
        self,
        *,
        input_path: str,
        output_path: str,
        target: VideoInfo,
        vcodec: str = "libx264",
        acodec: str = "aac",
        crf: int = 18,
        preset: str = "slow",
    ) -> str:
        inp = ffmpeg.input(input_path)

        if (
            target.video_stream is None
            or target.video_stream.width is None
            or target.video_stream.height is None
        ):
            raise RuntimeError("Target missing width/height for transcode")

        tgt_w = int(target.video_stream.width)
        tgt_h = int(target.video_stream.height)

        v = inp.video.filter("setpts", "PTS-STARTPTS").filter("scale", tgt_w, tgt_h)

        if target.video_stream.fps:
            v = v.filter("fps", str(target.video_stream.fps))

        if target.video_stream.pix_fmt:
            v = v.filter("format", target.video_stream.pix_fmt)

        if target.video_stream.sample_aspect_ratio:
            v = v.filter("setsar", target.video_stream.sample_aspect_ratio)
        if target.video_stream.display_aspect_ratio:
            v = v.filter("setdar", target.video_stream.display_aspect_ratio)

        output_kwargs = {
            "vcodec": vcodec,
            "crf": crf,
            "preset": preset,
            "pix_fmt": target.video_stream.pix_fmt or "yuv420p",
        }

        if target.audio_stream:
            sample_fmt = target.audio_stream.sample_fmt or "fltp"
            sample_rate = (
                int(target.audio_stream.sample_rate)
                if target.audio_stream.sample_rate
                else 48000
            )
            ch_layout = target.audio_stream.channel_layout or (
                "stereo" if (target.audio_stream.channels or 2) >= 2 else "mono"
            )

            a = inp.audio.filter(
                "aformat",
                sample_fmts=sample_fmt,
                sample_rates=sample_rate,
                channel_layouts=ch_layout,
            ).filter("asetpts", "PTS-STARTPTS")

            output_kwargs["acodec"] = acodec
            output_kwargs["audio_bitrate"] = target.audio_stream.bit_rate or "128k"

            stmt = ffmpeg.output(v, a, output_path, **output_kwargs).overwrite_output()

        else:
            stmt = ffmpeg.output(v, output_path, **output_kwargs).overwrite_output()

        try:
            stmt.run(capture_stdout=True, capture_stderr=True)
        except ffmpeg.Error as e:
            stderr = getattr(e, "stderr", None)
            msg = stderr.decode(errors="ignore") if stderr else str(e)
            raise RuntimeError(f"ffmpeg transcode failed: {msg}") from e

        return output_path


def _compare_target_with_current(
    *,
    current_params: VideoInfo,
    target_params: VideoInfo,
) -> bool:
    return (
        current_params.video_stream == target_params.video_stream
        and current_params.audio_stream == target_params.audio_stream
    )


def _build_target_from_two(
    main: VideoInfo,
    join: VideoInfo,
) -> VideoInfo:
    if main.video_stream is None or join.video_stream is None:
        raise RuntimeError("Missing video stream info for build target")

    target_video = VideoStreamInfo()

    # Width | Height
    def _is_horizontal(v: VideoStreamInfo) -> bool:
        if v.width is None or v.height is None:
            return True
        return (v.width / v.height) >= 1.0

    def _safe_int(v: int | None = None, default: int = 0) -> int:
        return int(v) if v is not None else default

    main_w = _safe_int(main.video_stream.width)
    main_h = _safe_int(main.video_stream.height)
    join_w = _safe_int(join.video_stream.width)
    join_h = _safe_int(join.video_stream.height)

    main_horizontal = _is_horizontal(main.video_stream)
    join_horizontal = _is_horizontal(join.video_stream)

    if main_horizontal == join_horizontal:
        target_w = max(v for v in (main_w, join_w) if v is not None)
        target_h = max(v for v in (main_h, join_h) if v is not None)
    else:
        target_h = max(main_h, join_h)

        def scaled_width_to_height(orig_w: int, orig_h: int, tgt_h: int) -> int:
            if orig_h == 0:
                return orig_w
            return int(round(orig_w * (tgt_h / orig_h)))

        scaled_main_w = scaled_width_to_height(main_w, main_h, target_h)
        scaled_join_w = scaled_width_to_height(join_w, join_h, target_h)

        target_w = max(scaled_main_w, scaled_join_w)

    if target_w <= 0 or target_h <= 0:
        raise RuntimeError("Computed invalid target resolution")

    target_video.width = target_w
    target_video.height = target_h

    # Pix_FMT | fps
    target_video.pix_fmt = "yuv420p"
    if main.video_stream.fps and join.video_stream.fps:
        target_video.fps = max(main.video_stream.fps, join.video_stream.fps)
    else:
        target_video.fps = main.video_stream.fps or join.video_stream.fps or 60.0

    # DAR | SAR
    def _parse_ratio_string_or_none(s: str | None = None) -> float | None:
        if not s:
            return None
        s = s.strip()
        if ":" in s:
            a, b = s.split(":")
            try:
                return float(a) / float(b)
            except Exception:
                return None
        if "/" in s:
            a, b = s.split("/")
            try:
                return float(a) / float(b)
            except Exception:
                return None
        try:
            return float(s)
        except Exception:
            return None

    def _effective_dar_float(
        width: int, height: int, sar: str | None = None, dar: str | None = None
    ) -> float:
        dar_val = _parse_ratio_string_or_none(dar)
        if dar_val:
            return dar_val
        sar_val = _parse_ratio_string_or_none(sar)
        if sar_val:
            return sar_val * (width / height)
        return width / height

    dar_main = _effective_dar_float(
        main_w,
        main_h,
        main.video_stream.sample_aspect_ratio,
        main.video_stream.display_aspect_ratio,
    )
    dar_join = _effective_dar_float(
        join_w,
        join_h,
        join.video_stream.sample_aspect_ratio,
        join.video_stream.display_aspect_ratio,
    )

    chosen_dar = max(dar_main, dar_join)

    frac = Fraction(chosen_dar).limit_denominator(1000)
    target_video.display_aspect_ratio = f"{frac.numerator}/{frac.denominator}"

    target = VideoInfo(video_stream=target_video)
    target.video_format = main.video_format

    if not main.audio_stream and not join.audio_stream:
        return target

    target_audio = AudioStreamInfo()

    def pick_sample_rate(*values: int | None) -> int | None:
        valid = [v for v in values if v is not None and v != 0]
        if valid:
            return max(valid)
        return None

    target_audio.sample_rate = pick_sample_rate(
        main.audio_stream.sample_rate if main.audio_stream else None,
        join.audio_stream.sample_rate if join.audio_stream else None,
    )

    # Audio channels | channel_layout
    def get_channels_from_two(main: VideoInfo, join: VideoInfo) -> tuple[int, str]:
        channel_layout_index = {
            "mono": 0,
            "stereo": 1,
            "2.1": 2,
            "3.0": 3,
            "3.0(back)": 4,
            "4.0": 5,
            "quad": 6,
            "quad(side)": 7,
            "5.0": 8,
            "5.0(side)": 9,
            "5.1": 10,
            "5.1(side)": 11,
            "6.0": 12,
            "6.0(front)": 13,
            "6.1": 14,
            "6.1(back)": 15,
            "6.1(front)": 16,
            "7.0": 17,
            "7.0(front)": 18,
            "7.1": 19,
            "7.1(wide)": 20,
            "7.1(wide-side)": 21,
        }

        if main.audio_stream is None and join.audio_stream is None:
            return (2, "stereo")

        better_channels = max(
            int(getattr(main.audio_stream, "channels", 0) or 0),
            int(getattr(join.audio_stream, "channels", 0) or 0),
        )

        main_cl_index = channel_layout_index.get(
            getattr(main.audio_stream, "channel_layout", None) or "stereo", 1
        )
        join_cl_index = channel_layout_index.get(
            getattr(join.audio_stream, "channel_layout", None) or "stereo", 1
        )

        better_idx = max(main_cl_index, join_cl_index)
        reverse_channel_layout_index = {v: k for k, v in channel_layout_index.items()}
        better_layout = reverse_channel_layout_index.get(better_idx, "stereo")

        return (better_channels, better_layout)

    channels, channel_layout = get_channels_from_two(main=main, join=join)
    target_audio.channels = channels
    target_audio.channel_layout = channel_layout

    return target
