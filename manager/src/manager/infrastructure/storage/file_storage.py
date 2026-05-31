from os import PathLike

from s3lib import FileDownloadStreamProto, FileStream, S3StorageProto

from manager.application import dto


class FileStorage:
    def __init__(self, s3_storage: S3StorageProto) -> None:
        self._s3_storage = s3_storage

    async def download(self, path: str) -> bytes:
        return await self._s3_storage.download(path)

    async def download_stream(self, path: str) -> FileDownloadStreamProto:
        return await self._s3_storage.download_stream(path)

    async def upload(
        self,
        path: str,
        content: bytes | FileStream,
        metadata: dto.FileUploadMetadataDTO,
    ) -> None:
        await self._s3_storage.upload(
            path=path,
            content=content,
            content_type=metadata.content_type,
            ttl_seconds=metadata.ttl_seconds,
            metadata={"file_type": metadata.file_type.value},
        )

    async def upload_file(
        self,
        path: str,
        file_path: str | PathLike[str],
        metadata: dto.FileUploadMetadataDTO,
    ) -> None:
        await self._s3_storage.upload_file(
            path=path,
            file_path=file_path,
            content_type=metadata.content_type,
            ttl_seconds=metadata.ttl_seconds,
            metadata={"file_type": metadata.file_type.value},
        )

    async def download_to_file(
        self,
        path: str,
        file_path: str | PathLike[str],
    ) -> None:
        await self._s3_storage.download_to_file(path=path, file_path=file_path)

    async def delete(self, *paths: str) -> None:
        await self._s3_storage.delete(*paths)
