from typing import Protocol

from worker.infrastructure.video_processor_v2.dto.video import VideoInfo


class JoinOperationProcessor(Protocol):
    def prepare_videos_for_concat(
        self, main_video_path: str, join_video_path: str, tmpdir: str
    ) -> tuple[str, str]: ...

    def concat(
        self,
        main_file_path: str,
        main_file_info: VideoInfo,
        join_video_path: str,
        join_video_info: VideoInfo,
        output: str,
    ) -> str: ...
