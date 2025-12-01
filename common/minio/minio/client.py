from datetime import UTC, datetime

from aiobotocore.session import get_session  # type: ignore
from types_aiobotocore_s3.client import S3Client

from minio.config import MinioConfig

DEFAULT_CONTENT_TYPE = "binary/octet-stream"


# https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_s3/client/
class MinioClient:
    def __init__(self, config: MinioConfig) -> None:
        self.session = get_session()
        self.endpoint = config.endpoint
        self.access_key = config.access_key
        self.secret_key = config.secret_key
        self.region = config.region
        self.bucket = config.bucket
        self.url_default_ttl = config.url_default_ttl
        self.file_default_ttl = config.file_default_ttl

    def _client(self) -> S3Client:
        return self.session.create_client(  # type: ignore[no-any-return]
            "s3",
            endpoint_url=self.endpoint,
            region_name=self.region,
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key,
        )

    async def create_bucket(self) -> None:
        """Create bucket if not exist"""
        async with self._client() as client:
            response = await client.list_buckets()
            existing_buckets = [b["Name"] for b in response.get("Buckets", [])]
            if self.bucket not in existing_buckets:
                await client.create_bucket(Bucket=self.bucket)

    async def upload(
        self,
        name: str,
        content: bytes,
        content_type: str | None = None,
        ttl_seconds: int | None = None,
    ) -> None:
        """Upload file and store TTL in metadata if provided."""
        expires_at = int(datetime.now(UTC).timestamp()) + (
            ttl_seconds or self.file_default_ttl
        )
        metadata = {"expires_at": str(expires_at)} if expires_at else {}

        async with self._client() as client:
            await client.put_object(
                Bucket=self.bucket,
                Key=name,
                Body=content,
                Metadata=metadata,
                ContentType=content_type or DEFAULT_CONTENT_TYPE,
            )

    async def download(self, name: str) -> bytes:
        """Download file without TTL validation."""
        async with self._client() as client:
            resp = await client.get_object(Bucket=self.bucket, Key=name)
            return await resp["Body"].read()  # type: ignore[no-any-return]

    async def is_expired(self, name: str) -> bool:
        """Check TTL without performing download."""
        async with self._client() as client:
            head = await client.head_object(Bucket=self.bucket, Key=name)
        expires_at = head.get("Metadata", {}).get("expires_at")
        return expires_at is not None and int(expires_at) < int(
            datetime.now(UTC).timestamp()
        )

    async def get_metadata(self, name: str) -> dict[str, str]:
        async with self._client() as client:
            head = await client.head_object(Bucket=self.bucket, Key=name)
        return head.get("Metadata", {})

    async def delete(self, name: str) -> None:
        async with self._client() as client:
            await client.delete_object(
                Bucket=self.bucket,
                Key=name,
            )

    async def presigned_download_url(
        self,
        name: str,
        ttl_seconds: int | None = None,
    ) -> str:
        """Generate a presigned URL for temporary secure download."""
        async with self._client() as client:
            return await client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.bucket, "Key": name},
                ExpiresIn=ttl_seconds or self.url_default_ttl,
            )

    async def presigned_upload_url(
        self, name: str, ttl_seconds: int | None = None
    ) -> str:
        """
        Generate a presigned URL for temporary *client-side* upload (browser/mobile).
        """
        async with self._client() as client:
            return await client.generate_presigned_url(
                "put_object",
                Params={"Bucket": self.bucket, "Key": name},
                ExpiresIn=ttl_seconds or self.url_default_ttl,
            )
