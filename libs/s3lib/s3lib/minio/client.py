import asyncio
import io
import logging
import uuid
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from aiohttp import ClientResponse
from miniopy_async import Minio  # type: ignore[attr-defined]
from miniopy_async.deleteobjects import DeleteObject

from s3lib.config import S3Config
from s3lib.const import DEFAULT_CONTENT_TYPE, MB5
from s3lib.exception import S3DeleteError, S3Error
from s3lib.objects import FileDownloadStream
from s3lib.proto.proto import FileStream

logger = logging.getLogger(__name__)


class MinioClient:
    def __init__(self, config: S3Config) -> None:
        self.config = config
        self._client = Minio(
            endpoint=self.config.connect_endpoint,
            access_key=self.config.access_key,
            secret_key=self.config.secret_key,
            secure=self.config.secure,
        )
        logger.debug("Init minio client session")

    async def create_bucket(self) -> None:
        try:
            buckets = await self._client.list_buckets()
        except Exception as e:
            raise S3Error(f"Error on get list of buckets: {e}") from e

        existing = [bucket.name for bucket in buckets]
        if self.config.bucket not in existing:
            try:
                await self._client.make_bucket(self.config.bucket)
            except Exception as e:
                raise S3Error(f"Error on make bucket `{self.config.bucket}`: {e}") from e
            logger.debug("Created bucket", extra={"bucket_name": self.config.bucket})
        else:
            logger.debug(
                "Bucket already exist", extra={"bucket_name": self.config.bucket}
            )

    async def upload(
        self,
        path: str | uuid.UUID,
        content: bytes | io.BytesIO | FileStream,
        content_type: str | None = None,
        ttl_seconds: int | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> None:
        """Upload file and store TTL in metadata if provided."""
        if not isinstance(path, str):
            path = str(path)

        if content_type is None:
            content_type = DEFAULT_CONTENT_TYPE

        if ttl_seconds is None:
            ttl_seconds = self.config.file_default_ttl

        expires_at = int(datetime.now(UTC).timestamp()) + ttl_seconds
        prepared_metadata = {
            str(key): str(value) for key, value in (metadata or {}).items()
        }
        prepared_metadata["expires_at"] = str(expires_at)

        content_size = -1
        if isinstance(content, bytes):
            content_size = len(content)
            content = io.BytesIO(content)

        logger.debug(
            "Upload file",
            extra={
                "bucket_name": self.config.bucket,
                "bucket_filepath": path,
                "file_content_type": content_type,
                "file_metadata": prepared_metadata,
            },
        )

        if isinstance(content, io.BytesIO):
            logger.debug(
                "Upload, bytes",
                extra={
                    "bucket_name": self.config.bucket,
                    "bucket_filepath": path,
                    "file_size": content_size,
                },
            )
            try:
                await self._client.put_object(
                    bucket_name=self.config.bucket,
                    object_name=path,
                    data=content,
                    content_type=content_type,
                    length=content_size,
                    metadata=prepared_metadata,
                )
            except Exception as e:
                raise S3Error(f"Error on upload file `{path}`: {e}") from e
            return

        async with self._client.multipart_uploader(
            bucket_name=self.config.bucket,
            object_name=path,
            content_type=content_type,
            metadata=prepared_metadata,
        ) as uploader:
            tasks: list[Any] = []
            part_number = 1
            async for chunk in content:
                logger.debug(
                    "Upload, multipart chunk",
                    extra={
                        "bucket_name": self.config.bucket,
                        "bucket_filepath": path,
                        "file_size": len(chunk),
                        "file_upload_part_number": part_number,
                    },
                )
                try:
                    await uploader.upload_part(data=chunk, part_number=part_number)
                except Exception as e:
                    raise S3Error(f"Error on upload multipart file `{path}`: {e}") from e
                part_number += 1
            await asyncio.gather(*tasks)

    async def delete(self, *paths: str) -> None:
        """Delete files"""
        try:
            errors = await self._client.remove_objects(
                bucket_name=self.config.bucket,
                delete_object_list=[DeleteObject(name=item) for item in paths],
            )
        except Exception as e:
            raise S3Error(f"Error on delete files: {e}") from e
        if len(errors) != 0:
            message = (
                f"Error on delete files from bucket - `{self.config.bucket}`"
                f", files: {[e.name for e in errors]}"
            )
            raise S3DeleteError(message)

    async def download(self, path: str) -> bytes:
        """Download file"""
        stream = await self.download_stream(path=path)
        try:
            chunks: list[bytes] = []
            async for chunk in stream:
                chunks.append(chunk)
            return b"".join(chunks)
        except S3Error:
            raise
        except Exception as e:
            raise S3Error(f"Error on download file, read content `{path}`: {e}") from e
        finally:
            await stream.close()

    async def download_stream(
        self,
        path: str,
        chunk_size: int = MB5,
    ) -> FileDownloadStream:
        """Download file as stream"""
        try:
            response: ClientResponse = await self._client.get_object(
                bucket_name=self.config.bucket, object_name=path
            )
        except Exception as e:
            raise S3Error(f"Error on open download stream `{path}`: {e}") from e
        return FileDownloadStream(response=response, chunk_size=chunk_size)

    async def get_metadata(self, path: str) -> dict[str, str]:
        """Get file metadata."""
        try:
            stat = await self._client.stat_object(
                bucket_name=self.config.bucket, object_name=path
            )
        except Exception as e:
            raise S3Error(f"Error on get file metadata `{path}`: {e}") from e
        result: dict[str, str] = {}
        for key, value in (stat.metadata or {}).items():
            normalized = key
            if normalized.startswith("x-amz-meta-"):
                normalized = normalized[len("x-amz-meta-") :]
            result[normalized] = value
        return result

    async def is_expired(self, path: str) -> bool:
        """Check TTL file"""
        metadata = await self.get_metadata(path)
        expires_at = metadata.get("expires_at")
        return expires_at is not None and int(expires_at) < int(
            datetime.now(UTC).timestamp()
        )

    async def close(self) -> None:
        try:
            await self._client.close_session()
        except Exception as e:
            raise S3Error(f"Error on close session: {e}") from e
        logger.debug("Close minio client session")
