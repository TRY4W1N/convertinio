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

    async def delete(self, *paths: str) -> None: ...
