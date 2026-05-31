import asyncio
import io
import logging
import uuid
from collections.abc import AsyncIterator, Mapping
from datetime import UTC, datetime
from os import PathLike
from typing import Any

import aioboto3  # type: ignore[import-untyped]
from aiobotocore.config import AioConfig  # type: ignore[import-untyped]
from boto3.s3.transfer import TransferConfig  # type: ignore[import-untyped]
from botocore.exceptions import ClientError  # type: ignore[import-untyped]

from s3lib.config import S3Config
from s3lib.const import DEFAULT_CONTENT_TYPE, GB5, MB5
from s3lib.exception import S3DeleteError, S3Error
from s3lib.objects import FileDownloadStream
from s3lib.proto.proto import FileStream

logger = logging.getLogger(__name__)


class RustFSClient:
    def __init__(self, config: S3Config) -> None:
        self.config = config
        self._session = aioboto3.Session()
        self._transfer_config = TransferConfig(
            multipart_threshold=self.config.multipart_threshold_bytes,
            multipart_chunksize=self.config.multipart_part_size_bytes,
            max_concurrency=self.config.transfer_max_concurrency,
            use_threads=self.config.transfer_use_threads,
        )
        self._client_context: Any | None = None
        self._client: Any | None = None
        logger.debug("Init rustfs client")

    async def create_bucket(self) -> None:
        client = await self._get_client()
        try:
            await client.head_bucket(Bucket=self.config.bucket)
        except ClientError as e:
            if _client_error_status(e) != 404:
                raise S3Error(f"Error on get bucket `{self.config.bucket}`: {e}") from e
        else:
            logger.debug(
                "Bucket already exist", extra={"bucket_name": self.config.bucket}
            )
            return

        try:
            await client.create_bucket(Bucket=self.config.bucket)
        except Exception as e:
            raise S3Error(f"Error on make bucket `{self.config.bucket}`: {e}") from e
        logger.debug("Created bucket", extra={"bucket_name": self.config.bucket})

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

        logger.info(
            "Upload file",
            extra={
                "bucket_name": self.config.bucket,
                "bucket_filepath": path,
                "content_kind": _content_kind(content),
                "file_content_type": content_type,
                "file_metadata": prepared_metadata,
            },
        )

        if isinstance(content, bytes):
            await self._upload_bytes(
                path=path,
                content=content,
                content_type=content_type,
                metadata=prepared_metadata,
            )
            return

        if isinstance(content, io.BytesIO):
            await self._upload_bytesio(
                path=path,
                content=content,
                content_type=content_type,
                metadata=prepared_metadata,
            )
            return

        await self._upload_stream(
            path=path,
            content=content,
            content_type=content_type,
            metadata=prepared_metadata,
        )

    async def upload_file(
        self,
        path: str | uuid.UUID,
        file_path: str | PathLike[str],
        content_type: str | None = None,
        ttl_seconds: int | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> None:
        """Upload local file using boto managed transfer."""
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

        logger.info(
            "Upload local file",
            extra={
                "bucket_name": self.config.bucket,
                "bucket_filepath": path,
                "local_file_path": str(file_path),
                "file_content_type": content_type,
                "file_metadata": prepared_metadata,
            },
        )
        client = await self._get_client()
        try:
            await client.upload_file(
                Filename=str(file_path),
                Bucket=self.config.bucket,
                Key=path,
                ExtraArgs=_upload_extra_args(
                    content_type=content_type,
                    metadata=prepared_metadata,
                ),
                Config=self._transfer_config,
            )
        except Exception as e:
            logger.exception(
                "RustFS local file upload failed",
                extra={
                    "bucket_name": self.config.bucket,
                    "bucket_filepath": path,
                    "local_file_path": str(file_path),
                },
            )
            raise S3Error(
                f"Error on upload local file `{file_path}` to `{path}`: {e}"
            ) from e
        logger.info(
            "Uploaded local file",
            extra={
                "bucket_name": self.config.bucket,
                "bucket_filepath": path,
                "local_file_path": str(file_path),
            },
        )

    async def _upload_bytes(
        self,
        *,
        path: str,
        content: bytes,
        content_type: str,
        metadata: dict[str, str],
    ) -> None:
        file_size = len(content)
        logger.info(
            "Upload bytes object",
            extra={
                "bucket_name": self.config.bucket,
                "bucket_filepath": path,
                "file_size": file_size,
            },
        )

        if file_size > GB5:
            await self._upload_multipart(
                path=path,
                chunks=_iter_bytes_chunks(
                    content,
                    self.config.multipart_part_size_bytes,
                ),
                content_type=content_type,
                metadata=metadata,
            )
            return

        await self._upload_put_object(
            path=path,
            content=content,
            file_size=file_size,
            content_type=content_type,
            metadata=metadata,
        )

    async def _upload_bytesio(
        self,
        *,
        path: str,
        content: io.BytesIO,
        content_type: str,
        metadata: dict[str, str],
    ) -> None:
        start_position = content.tell()
        content.seek(0, io.SEEK_END)
        content_size = content.tell() - start_position
        content.seek(start_position)

        logger.info(
            "Upload bytesio object",
            extra={
                "bucket_name": self.config.bucket,
                "bucket_filepath": path,
                "file_size": content_size,
            },
        )

        if content_size > GB5:
            await self._upload_multipart(
                path=path,
                chunks=_iter_bytesio_chunks(
                    content,
                    self.config.multipart_part_size_bytes,
                    content_size,
                ),
                content_type=content_type,
                metadata=metadata,
            )
            return

        await self._upload_put_object(
            path=path,
            content=content.read(content_size),
            file_size=content_size,
            content_type=content_type,
            metadata=metadata,
        )

    async def _upload_put_object(
        self,
        *,
        path: str,
        content: bytes,
        file_size: int,
        content_type: str,
        metadata: dict[str, str],
    ) -> None:
        client = await self._get_client()
        try:
            await client.put_object(
                Bucket=self.config.bucket,
                Key=path,
                Body=content,
                ContentType=content_type,
                Metadata=metadata,
            )
        except asyncio.CancelledError:
            logger.exception(
                "RustFS put object upload cancelled",
                extra={
                    "bucket_name": self.config.bucket,
                    "bucket_filepath": path,
                    "file_size": file_size,
                },
            )
            raise
        except Exception as e:
            logger.exception(
                "RustFS put object upload failed",
                extra={
                    "bucket_name": self.config.bucket,
                    "bucket_filepath": path,
                    "file_size": file_size,
                },
            )
            raise S3Error(f"Error on upload file `{path}`: {e}") from e
        logger.info(
            "Uploaded put object",
            extra={
                "bucket_name": self.config.bucket,
                "bucket_filepath": path,
                "file_size": file_size,
            },
        )

    async def _upload_stream(
        self,
        *,
        path: str,
        content: FileStream,
        content_type: str,
        metadata: dict[str, str],
    ) -> None:
        await self._upload_multipart(
            path=path,
            chunks=_coalesce_chunks(
                content,
                self.config.multipart_part_size_bytes,
            ),
            content_type=content_type,
            metadata=metadata,
        )

    async def _upload_fileobj(
        self,
        *,
        path: str,
        fileobj: io.BytesIO,
        file_size: int,
        content_type: str,
        metadata: dict[str, str],
    ) -> None:
        logger.info(
            "Upload managed file object",
            extra={
                "bucket_name": self.config.bucket,
                "bucket_filepath": path,
                "file_size": file_size,
            },
        )
        client = await self._get_client()
        try:
            await client.upload_fileobj(
                Fileobj=fileobj,
                Bucket=self.config.bucket,
                Key=path,
                ExtraArgs=_upload_extra_args(
                    content_type=content_type,
                    metadata=metadata,
                ),
                Config=self._transfer_config,
            )
        except Exception as e:
            logger.exception(
                "RustFS managed file object upload failed",
                extra={
                    "bucket_name": self.config.bucket,
                    "bucket_filepath": path,
                    "file_size": file_size,
                },
            )
            raise S3Error(f"Error on upload file `{path}`: {e}") from e
        logger.info(
            "Uploaded managed file object",
            extra={
                "bucket_name": self.config.bucket,
                "bucket_filepath": path,
                "file_size": file_size,
            },
        )

    async def _upload_multipart(
        self,
        *,
        path: str,
        chunks: AsyncIterator[bytes],
        content_type: str,
        metadata: dict[str, str],
    ) -> None:
        client = await self._get_client()
        upload_id: str | None = None
        try:
            parts: list[dict[str, str | int]] = []
            part_number = 1
            async for chunk in chunks:
                if upload_id is None:
                    logger.info(
                        "Start multipart upload",
                        extra={
                            "bucket_name": self.config.bucket,
                            "bucket_filepath": path,
                            "file_content_type": content_type,
                            "file_metadata": metadata,
                        },
                    )
                    response = await client.create_multipart_upload(
                        Bucket=self.config.bucket,
                        Key=path,
                        ContentType=content_type,
                        Metadata=metadata,
                    )
                    upload_id = str(response["UploadId"])
                logger.info(
                    "Upload multipart chunk",
                    extra={
                        "bucket_name": self.config.bucket,
                        "bucket_filepath": path,
                        "file_size": len(chunk),
                        "file_upload_part_number": part_number,
                    },
                )
                upload_part_response = await client.upload_part(
                    Bucket=self.config.bucket,
                    Key=path,
                    UploadId=upload_id,
                    PartNumber=part_number,
                    Body=chunk,
                )
                parts.append(
                    {
                        "ETag": str(upload_part_response["ETag"]),
                        "PartNumber": part_number,
                    }
                )
                part_number += 1

            if upload_id is None:
                await self._upload_fileobj(
                    path=path,
                    fileobj=io.BytesIO(),
                    file_size=0,
                    content_type=content_type,
                    metadata=metadata,
                )
                return

            await client.complete_multipart_upload(
                Bucket=self.config.bucket,
                Key=path,
                UploadId=upload_id,
                MultipartUpload={"Parts": parts},
            )
        except asyncio.CancelledError:
            logger.exception(
                "RustFS multipart upload cancelled",
                extra={
                    "bucket_name": self.config.bucket,
                    "bucket_filepath": path,
                    "file_upload_id": upload_id,
                },
            )
            if upload_id is not None:
                await self._abort_multipart_upload(path=path, upload_id=upload_id)
            raise
        except Exception as e:
            logger.exception(
                "RustFS multipart upload failed",
                extra={
                    "bucket_name": self.config.bucket,
                    "bucket_filepath": path,
                    "file_upload_id": upload_id,
                },
            )
            if upload_id is not None:
                await self._abort_multipart_upload(path=path, upload_id=upload_id)
            raise S3Error(f"Error on upload multipart file `{path}`: {e}") from e
        logger.info(
            "Completed multipart upload",
            extra={
                "bucket_name": self.config.bucket,
                "bucket_filepath": path,
                "file_upload_id": upload_id,
                "file_upload_parts": len(parts),
            },
        )

    async def _abort_multipart_upload(self, *, path: str, upload_id: str) -> None:
        client = await self._get_client()
        try:
            await client.abort_multipart_upload(
                Bucket=self.config.bucket,
                Key=path,
                UploadId=upload_id,
            )
        except Exception:
            logger.exception("Failed to abort rustfs multipart upload")

    async def delete(self, *paths: str) -> None:
        """Delete files"""
        if not paths:
            return

        client = await self._get_client()
        errors: list[str] = []
        for chunk in _iter_chunks(list(paths), 1000):
            try:
                response = await client.delete_objects(
                    Bucket=self.config.bucket,
                    Delete={"Objects": [{"Key": path} for path in chunk]},
                )
            except Exception as e:
                logger.exception("Error on delete files from rustfs: %s", e)
                errors.extend(chunk)
                continue

            response_errors = response.get("Errors", [])
            if isinstance(response_errors, list):
                for error in response_errors:
                    if isinstance(error, Mapping):
                        key = error.get("Key")
                        errors.append(str(key))

        if errors:
            message = (
                f"Error on delete files from bucket - `{self.config.bucket}`"
                f", files: {errors}"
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

    async def download_to_file(
        self,
        path: str,
        file_path: str | PathLike[str],
    ) -> None:
        """Download S3 object to local file using boto managed transfer."""
        client = await self._get_client()
        try:
            await client.download_file(
                Bucket=self.config.bucket,
                Key=path,
                Filename=str(file_path),
                Config=self._transfer_config,
            )
        except Exception as e:
            raise S3Error(
                f"Error on download file `{path}` to `{file_path}`: {e}"
            ) from e

    async def download_stream(
        self,
        path: str,
        chunk_size: int = MB5,
    ) -> FileDownloadStream:
        """Download file as stream"""
        client = await self._get_client()
        try:
            response = await client.get_object(Bucket=self.config.bucket, Key=path)
        except Exception as e:
            raise S3Error(f"Error on open download stream `{path}`: {e}") from e
        return FileDownloadStream(
            response=_BotoResponseStream(response=response),
            chunk_size=chunk_size,
        )

    async def get_metadata(self, path: str) -> dict[str, str]:
        """Get file metadata."""
        client = await self._get_client()
        try:
            response = await client.head_object(Bucket=self.config.bucket, Key=path)
        except Exception as e:
            raise S3Error(f"Error on get file metadata `{path}`: {e}") from e
        metadata = response.get("Metadata", {})
        if not isinstance(metadata, Mapping):
            return {}
        return {str(key): str(value) for key, value in metadata.items()}

    async def close(self) -> None:
        if self._client_context is None:
            return
        await self._client_context.__aexit__(None, None, None)
        self._client_context = None
        self._client = None
        logger.debug("Close rustfs client session")

    async def _get_client(self) -> Any:  # noqa: ANN401
        if self._client is not None:
            return self._client

        self._client_context = self._session.client(
            "s3",
            endpoint_url=self.config.connect_url,
            aws_access_key_id=self.config.access_key,
            aws_secret_access_key=self.config.secret_key,
            region_name=self.config.region,
            use_ssl=self.config.secure,
            config=AioConfig(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
            ),
        )
        self._client = await self._client_context.__aenter__()
        return self._client


class _BotoResponseStream:
    def __init__(self, response: Mapping[str, object]) -> None:
        self._response = response
        self._body: Any = response["Body"]
        self.content = _BotoResponseContent(self._body)

    @property
    def content_type(self) -> str | None:
        value = self._response.get("ContentType")
        return str(value) if value is not None else None

    @property
    def content_length(self) -> int | None:
        value = self._response.get("ContentLength")
        if isinstance(value, int):
            return value
        if isinstance(value, str):
            return int(value)
        return None

    @property
    def headers(self) -> Mapping[str, str]:
        metadata = self._response.get("ResponseMetadata", {})
        if not isinstance(metadata, Mapping):
            return {}
        headers = metadata.get("HTTPHeaders", {})
        if not isinstance(headers, Mapping):
            return {}
        return {str(key): str(value) for key, value in headers.items()}

    def close(self) -> None:
        close = getattr(self._body, "close", None)
        if close is not None:
            close()


class _BotoResponseContent:
    def __init__(self, body: Any) -> None:  # noqa: ANN401
        self._body = body

    async def iter_chunked(self, chunk_size: int) -> AsyncIterator[bytes]:
        while chunk := await self._body.read(chunk_size):
            yield chunk


async def _coalesce_chunks(
    content: FileStream,
    chunk_size: int,
) -> AsyncIterator[bytes]:
    buffer = bytearray()
    async for chunk in content:
        buffer.extend(chunk)
        while len(buffer) >= chunk_size:
            yield bytes(buffer[:chunk_size])
            del buffer[:chunk_size]
    if buffer:
        yield bytes(buffer)


async def _iter_bytes_chunks(content: bytes, chunk_size: int) -> AsyncIterator[bytes]:
    for index in range(0, len(content), chunk_size):
        yield content[index : index + chunk_size]


async def _iter_bytesio_chunks(
    content: io.BytesIO,
    chunk_size: int,
    content_size: int,
) -> AsyncIterator[bytes]:
    remaining_size = content_size
    while remaining_size > 0:
        chunk = content.read(min(chunk_size, remaining_size))
        if not chunk:
            return
        remaining_size -= len(chunk)
        yield chunk


def _upload_extra_args(
    *,
    content_type: str,
    metadata: dict[str, str],
) -> dict[str, object]:
    return {"ContentType": content_type, "Metadata": metadata}


def _content_kind(content: bytes | io.BytesIO | FileStream) -> str:
    if isinstance(content, bytes):
        return "bytes"
    if isinstance(content, io.BytesIO):
        return "bytesio"
    return "stream"


def _iter_chunks(items: list[str], chunk_size: int) -> list[list[str]]:
    return [
        items[index : index + chunk_size] for index in range(0, len(items), chunk_size)
    ]


def _client_error_status(error: ClientError) -> int | None:
    metadata = error.response.get("ResponseMetadata", {})
    status = metadata.get("HTTPStatusCode")
    return int(status) if status is not None else None
