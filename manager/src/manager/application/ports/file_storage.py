from os import PathLike
from typing import Protocol

from s3lib import FileDownloadStreamProto, FileStream

from manager.application import dto


class FileStorageProto(Protocol):
    async def download(self, path: str) -> bytes: ...

    async def download_stream(self, path: str) -> FileDownloadStreamProto: ...

    async def upload(
        self,
        path: str,
        content: bytes | FileStream,
        metadata: dto.FileUploadMetadataDTO,
    ) -> None: ...

    async def upload_file(
        self,
        path: str,
        file_path: str | PathLike[str],
        metadata: dto.FileUploadMetadataDTO,
    ) -> None: ...

    async def download_to_file(
        self,
        path: str,
        file_path: str | PathLike[str],
    ) -> None: ...

    async def delete(self, *paths: str) -> None: ...
