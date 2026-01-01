from typing import Protocol

from s3lib.proto import FileStream

from manager.application import dto


class FileStorageProto(Protocol):
    async def download(self, path: str) -> bytes: ...

    async def upload(
        self,
        path: str,
        content: bytes | FileStream,
        metadata: dto.FileUploadMetadataDTO,
    ) -> None: ...

    async def delete(self, *paths: str) -> None: ...
