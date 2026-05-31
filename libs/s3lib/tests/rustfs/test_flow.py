import io
import logging
import os
import uuid
from pathlib import Path
from typing import Self

import pytest

from s3lib import FileAsyncIterable, S3Config
from s3lib.const import MB5
from s3lib.exception import S3Error
from s3lib.rustfs.client import RustFSClient

pytestmark = pytest.mark.integration


class InMemoryAsyncFile:
    def __init__(self, content: bytes) -> None:
        self._content = content
        self._position = 0

    async def read(self, size: int) -> bytes:
        chunk = self._content[self._position : self._position + size]
        self._position += len(chunk)
        return chunk


class FailingAsyncStream:
    def __init__(self, chunks: list[bytes]) -> None:
        self._chunks = chunks
        self._position = 0

    @property
    def chunk_size(self) -> int:
        return MB5

    def __aiter__(self) -> Self:
        return self

    async def __anext__(self) -> bytes:
        if self._position >= len(self._chunks):
            raise RuntimeError("stream exploded")
        chunk = self._chunks[self._position]
        self._position += 1
        return chunk


def _object_name(name: str) -> str:
    return f"integration/{uuid.uuid4()}-{name}"


async def test_rustfs_upload_download_and_metadata(
    client_rustfs: RustFSClient,
) -> None:
    path = _object_name("bytes.bin")
    content = os.urandom(MB5 + 1)

    await client_rustfs.upload(
        path=path,
        content=content,
        content_type="application/octet-stream",
        metadata={"source": "integration"},
    )

    try:
        assert await client_rustfs.download(path) == content
        metadata = await client_rustfs.get_metadata(path)
        assert metadata["source"] == "integration"
        assert "expires_at" in metadata
    finally:
        await client_rustfs.delete(path)


async def test_rustfs_upload_bytes_above_configured_threshold_uses_put_object(
    client_rustfs: RustFSClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    path = _object_name("threshold-bytes.bin")
    content = os.urandom(MB5 + 1)
    client = RustFSClient(
        config=client_rustfs.config.model_copy(
            update={
                "multipart_threshold_bytes": MB5,
                "multipart_part_size_bytes": MB5,
            },
        ),
    )

    with caplog.at_level(logging.INFO, logger="s3lib.rustfs.client"):
        await client.upload(
            path=path,
            content=content,
            content_type="application/octet-stream",
        )

    try:
        assert await client.download(path) == content
        assert "Uploaded put object" in caplog.messages
        assert "Completed multipart upload" not in caplog.messages
    finally:
        await client.delete(path)
        await client.close()


async def test_rustfs_create_bucket_creates_missing_bucket(
    config: S3Config,
) -> None:
    bucket = f"convertinio-test-{uuid.uuid4().hex}"
    client = RustFSClient(config=config.model_copy(update={"bucket": bucket}))

    try:
        await client.create_bucket()
        await client.create_bucket()
    finally:
        raw_client = await client._get_client()
        await raw_client.delete_bucket(Bucket=bucket)
        await client.close()


async def test_rustfs_upload_bytesio_and_uuid_path(
    client_rustfs: RustFSClient,
) -> None:
    path = uuid.uuid4()
    content = io.BytesIO(b"skip-payload")
    content.seek(5)

    await client_rustfs.upload(path=path, content=content)

    try:
        assert await client_rustfs.download(str(path)) == b"payload"
    finally:
        await client_rustfs.delete(str(path))


async def test_rustfs_upload_file_and_download_to_file(
    client_rustfs: RustFSClient,
    tmp_path: Path,
) -> None:
    path = uuid.uuid4()
    input_path = tmp_path / "input.bin"
    output_path = tmp_path / "output.bin"
    content = os.urandom(MB5 + 1)
    input_path.write_bytes(content)

    await client_rustfs.upload_file(path=path, file_path=input_path)

    try:
        await client_rustfs.download_to_file(path=str(path), file_path=output_path)
        assert output_path.read_bytes() == content
    finally:
        await client_rustfs.delete(str(path))


async def test_rustfs_upload_empty_async_stream(
    client_rustfs: RustFSClient,
) -> None:
    path = _object_name("empty-stream.bin")

    await client_rustfs.upload(
        path=path,
        content=FileAsyncIterable(InMemoryAsyncFile(b"")),
    )

    try:
        assert await client_rustfs.download(path) == b""
    finally:
        await client_rustfs.delete(path)


async def test_rustfs_upload_async_stream_and_batch_delete(
    client_rustfs: RustFSClient,
) -> None:
    first_path = _object_name("stream.bin")
    second_path = _object_name("delete.bin")
    first_content = os.urandom(MB5 + 1)
    second_content = b"delete me"

    await client_rustfs.upload(
        path=first_path,
        content=FileAsyncIterable(
            InMemoryAsyncFile(first_content),
            chunk_size=1024 * 1024,
        ),
    )
    await client_rustfs.upload(path=second_path, content=second_content)

    assert await client_rustfs.download(first_path) == first_content
    await client_rustfs.delete(first_path, second_path)


async def test_rustfs_upload_stream_error_aborts_multipart(
    client_rustfs: RustFSClient,
) -> None:
    path = _object_name("broken-stream.bin")

    with pytest.raises(S3Error, match="Error on upload multipart file"):
        await client_rustfs.upload(
            path=path,
            content=FailingAsyncStream([os.urandom(MB5)]),
        )

    with pytest.raises(S3Error, match="Error on open download stream"):
        await client_rustfs.download_stream(path)


async def test_rustfs_download_stream_reads_chunks_and_metadata(
    client_rustfs: RustFSClient,
) -> None:
    path = _object_name("stream-download.bin")
    content = b"abcdef"

    await client_rustfs.upload(
        path=path,
        content=content,
        content_type="text/plain",
    )

    try:
        stream = await client_rustfs.download_stream(path=path, chunk_size=2)
        try:
            assert stream.content_type == "text/plain"
            assert stream.content_length == len(content)
            assert [chunk async for chunk in stream] == [b"ab", b"cd", b"ef"]
        finally:
            await stream.close()
            await stream.close()
    finally:
        await client_rustfs.delete(path)


async def test_rustfs_delete_handles_empty_and_batches(
    client_rustfs: RustFSClient,
) -> None:
    await client_rustfs.delete()
    await client_rustfs.delete(
        *[_object_name(f"missing-delete-{index}.bin") for index in range(1001)]
    )


async def test_rustfs_missing_objects_raise_s3_error(
    client_rustfs: RustFSClient,
    tmp_path: Path,
) -> None:
    missing_path = _object_name("missing.bin")

    with pytest.raises(S3Error, match="Error on open download stream"):
        await client_rustfs.download(missing_path)

    with pytest.raises(S3Error, match="Error on open download stream"):
        await client_rustfs.download_stream(missing_path)

    with pytest.raises(S3Error, match="Error on get file metadata"):
        await client_rustfs.get_metadata(missing_path)

    with pytest.raises(S3Error, match="Error on download file"):
        await client_rustfs.download_to_file(
            path=missing_path,
            file_path=tmp_path / "missing-output.bin",
        )


async def test_rustfs_upload_errors_raise_s3_error(
    config: S3Config,
    tmp_path: Path,
) -> None:
    client = RustFSClient(
        config=config.model_copy(update={"bucket": f"missing-{uuid.uuid4().hex}"}),
    )
    missing_file = tmp_path / "missing-input.bin"

    try:
        with pytest.raises(S3Error, match="Error on upload file"):
            await client.upload(path=_object_name("missing-bucket.bin"), content=b"data")

        with pytest.raises(S3Error, match="Error on upload local file"):
            await client.upload_file(
                path=_object_name("missing-local-file.bin"),
                file_path=missing_file,
            )
    finally:
        await client.close()


async def test_rustfs_create_bucket_error_raises_s3_error(
    config: S3Config,
) -> None:
    client = RustFSClient(
        config=config.model_copy(update={"access_key": "bad", "secret_key": "bad"}),
    )

    try:
        with pytest.raises(S3Error, match="Error on get bucket"):
            await client.create_bucket()
    finally:
        await client.close()


async def test_rustfs_delete_error_raises_s3_delete_error(
    config: S3Config,
) -> None:
    client = RustFSClient(
        config=config.model_copy(update={"bucket": f"missing-{uuid.uuid4().hex}"}),
    )

    try:
        with pytest.raises(S3Error, match="Error on delete files from bucket"):
            await client.delete(_object_name("missing-bucket-delete.bin"))
    finally:
        await client.close()


async def test_rustfs_close_without_open_client_is_noop(config: S3Config) -> None:
    client = RustFSClient(config=config)

    await client.close()
