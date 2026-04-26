from collections.abc import AsyncIterator

import pytest

from s3lib.exception import S3Error
from s3lib.objects import FileDownloadStream


class ContentStub:
    def __init__(
        self,
        chunks: list[bytes],
        error: Exception | None = None,
    ) -> None:
        self._chunks = chunks
        self._error = error
        self.chunk_size: int | None = None

    def iter_chunked(self, chunk_size: int) -> AsyncIterator[bytes]:
        self.chunk_size = chunk_size

        async def _iterator() -> AsyncIterator[bytes]:
            for chunk in self._chunks:
                yield chunk
            if self._error is not None:
                raise self._error

        return _iterator()


class ResponseStub:
    def __init__(
        self,
        *,
        chunks: list[bytes],
        content_type: str | None,
        content_length: int | None,
        headers: dict[str, str] | None = None,
        error: Exception | None = None,
    ) -> None:
        self.content = ContentStub(chunks=chunks, error=error)
        self.content_type = content_type
        self.content_length = content_length
        self.headers = headers or {}
        self.close_calls = 0

    def close(self) -> None:
        self.close_calls += 1


async def test_file_download_stream_reads_chunks_and_metadata() -> None:
    response = ResponseStub(
        chunks=[b"ab", b"cd"],
        content_type="text/plain",
        content_length=4,
    )
    stream = FileDownloadStream(response=response, chunk_size=2)

    assert stream.content_type == "text/plain"
    assert stream.content_length == 4
    result = b"".join([chunk async for chunk in stream])
    assert result == b"abcd"
    assert response.content.chunk_size == 2


async def test_file_download_stream_uses_header_fallback_for_content_type() -> None:
    response = ResponseStub(
        chunks=[b"x"],
        content_type=None,
        content_length=1,
        headers={"Content-Type": "application/octet-stream"},
    )
    stream = FileDownloadStream(response=response)

    assert stream.content_type == "application/octet-stream"


async def test_file_download_stream_close_is_idempotent() -> None:
    response = ResponseStub(
        chunks=[b"ab"],
        content_type=None,
        content_length=2,
    )
    stream = FileDownloadStream(response=response)

    await stream.close()
    await stream.close()

    assert response.close_calls == 1


async def test_file_download_stream_wraps_read_errors() -> None:
    response = ResponseStub(
        chunks=[],
        content_type=None,
        content_length=None,
        error=RuntimeError("boom"),
    )
    stream = FileDownloadStream(response=response)

    with pytest.raises(S3Error, match="Error on download stream read"):
        await stream.__anext__()
