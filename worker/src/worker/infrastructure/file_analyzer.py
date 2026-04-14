from common.application import schemas
from common.domain import enums

from worker.infrastructure.video_processor_v2.ffmpeg_helpers import get_video_info


class FileAnalyzerFFprobe:
    def analyze(
        self,
        file_path: str,
        analysis_type: enums.FileAnalysisType,
    ) -> schemas.FileAnalysisResultUnion:
        if analysis_type != enums.FileAnalysisType.MEDIA_INFO:
            raise ValueError(f"Unsupported analysis type: {analysis_type.value}")

        info = get_video_info(file_path)
        return schemas.VideoFileAnalysisResultSchema(
            kind=enums.FileType.VIDEO,
            duration_seconds=info.duration,
            format_name=info.format_name,
            format_long_name=info.format_long_name,
            video_stream=(
                None
                if info.video_stream is None
                else schemas.VideoFileAnalysisVideoStreamSchema(
                    codec=info.video_stream.codec,
                    width=info.video_stream.width,
                    height=info.video_stream.height,
                    fps=info.video_stream.fps,
                    pix_fmt=info.video_stream.pix_fmt,
                    sample_aspect_ratio=info.video_stream.sample_aspect_ratio,
                    display_aspect_ratio=info.video_stream.display_aspect_ratio,
                )
            ),
            audio_stream=(
                None
                if info.audio_stream is None
                else schemas.VideoFileAnalysisAudioStreamSchema(
                    codec=info.audio_stream.codec,
                    sample_rate=info.audio_stream.sample_rate,
                    channels=info.audio_stream.channels,
                    channel_layout=info.audio_stream.channel_layout,
                    bit_rate=info.audio_stream.bit_rate,
                    sample_fmt=info.audio_stream.sample_fmt,
                )
            ),
        )
