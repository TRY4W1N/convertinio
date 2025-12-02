import uuid
from datetime import UTC, datetime

from aiobotocore.session import get_session  # type: ignore
from types_aiobotocore_s3.client import S3Client

from minio.config import MinioConfig
from minio.const import DEFAULT_CONTENT_TYPE
from minio.objects import FileAsyncIterable, UploadPartResponse


# https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3/client/
class MinioClient:
    def __init__(self, config: MinioConfig) -> None:
        self.session = get_session()
        self.config = config

    def _client(self) -> S3Client:
        return self.session.create_client(  # type: ignore[no-any-return]
            "s3",
            endpoint_url=self.config.endpoint,
            region_name=self.config.region,
            aws_access_key_id=self.config.access_key,
            aws_secret_access_key=self.config.secret_key,
        )

    async def create_bucket(self) -> None:
        """Create bucket if not exist"""
        async with self._client() as client:
            response = await client.list_buckets()
            existing_buckets = [b["Name"] for b in response.get("Buckets", [])]
            if self.config.bucket not in existing_buckets:
                await client.create_bucket(Bucket=self.config.bucket)

    async def _upload_part_bytes(
        self,
        client: S3Client,
        upload_id: str,
        part_number: int,
        name: str,
        content: bytes,
    ) -> UploadPartResponse:
        resp = await client.upload_part(
            Bucket=self.config.bucket,
            Key=name,
            PartNumber=part_number,
            UploadId=upload_id,
            Body=content,
        )
        return UploadPartResponse(e_tag=resp["ETag"], part_number=part_number)

    async def upload(
        self,
        name: str | uuid.UUID,
        content: bytes | FileAsyncIterable,
        content_type: str | None = None,
        ttl_seconds: int | None = None,
    ) -> None:
        """Upload file and store TTL in metadata if provided."""
        name = str(name)
        expires_at = int(datetime.now(UTC).timestamp()) + (
            ttl_seconds or self.config.file_default_ttl
        )
        metadata = {"expires_at": str(expires_at)}
        async with self._client() as client:
            mpu = await client.create_multipart_upload(
                Bucket=self.config.bucket,
                Key=name,
                Metadata=metadata or {},
                ContentType=content_type or DEFAULT_CONTENT_TYPE,
            )
            upload_id = mpu["UploadId"]
            parts = []
            part_number = 1

            if isinstance(content, bytes):
                part_result = await self._upload_part_bytes(
                    client=client,
                    upload_id=upload_id,
                    part_number=part_number,
                    name=name,
                    content=content,
                )
                parts.append(part_result.to_dict())
            elif isinstance(content, FileAsyncIterable):
                async for chunk in content:
                    part_result = await self._upload_part_bytes(
                        client=client,
                        upload_id=upload_id,
                        part_number=part_number,
                        name=name,
                        content=chunk,
                    )
                    parts.append(part_result.to_dict())
                    part_number += 1
            else:
                raise NotImplementedError(f"Unknown content type: {type(content)}")
            await client.complete_multipart_upload(
                Bucket=self.config.bucket,
                Key=name,
                UploadId=upload_id,
                MultipartUpload={"Parts": parts},  # type: ignore[typeddict-item]
            )

    async def download(self, name: str) -> bytes:
        """Download file without TTL validation."""
        async with self._client() as client:
            resp = await client.get_object(Bucket=self.config.bucket, Key=name)
            return await resp["Body"].read()  # type: ignore[no-any-return]

    async def is_expired(self, name: str) -> bool:
        """Check TTL without performing download."""
        async with self._client() as client:
            head = await client.head_object(Bucket=self.config.bucket, Key=name)
        expires_at = head.get("Metadata", {}).get("expires_at")
        return expires_at is not None and int(expires_at) < int(
            datetime.now(UTC).timestamp()
        )

    async def get_metadata(self, name: str) -> dict[str, str]:
        async with self._client() as client:
            head = await client.head_object(Bucket=self.config.bucket, Key=name)
        return head.get("Metadata", {})

    async def delete(self, name: str) -> None:
        async with self._client() as client:
            await client.delete_object(
                Bucket=self.config.bucket,
                Key=name,
            )

    # async def presigned_download_url(
    #     self,
    #     name: str,
    #     ttl_seconds: int | None = None,
    # ) -> str:
    #     """Generate a presigned URL for temporary secure download."""
    #     async with self._client() as client:
    #         return await client.generate_presigned_url(
    #             "get_object",
    #             Params={"Bucket": self.config.bucket, "Key": name},
    #             ExpiresIn=ttl_seconds or self.config.url_default_ttl,
    #         )

    # async def presigned_upload_url(
    #     self, name: str, ttl_seconds: int | None = None
    # ) -> str:
    #     """
    #     Generate a presigned URL for temporary *client-side* upload (browser/mobile).
    #     """
    #     async with self._client() as client:
    #         return await client.generate_presigned_url(
    #             "put_object",
    #             Params={"Bucket": self.bucket, "Key": name},
    #             ExpiresIn=ttl_seconds or self.url_default_ttl,
    #         )
