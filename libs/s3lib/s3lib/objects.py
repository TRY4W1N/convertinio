from collections.abc import AsyncIterator, Mapping
from dataclasses import dataclass
from typing import Any, Protocol, Self

from s3lib.const import MB5
from s3lib.exception import S3Error
from s3lib.proto import FileProto
from s3lib.proto.proto import FileDownloadStreamProto


class ResponseContentProto(Protocol):
    def iter_chunked(self, chunk_size: int) -> AsyncIterator[bytes]: ...


class ResponseStreamProto(Protocol):
    @property
    def content(self) -> ResponseContentProto: ...

    @property
    def content_type(self) -> str | None: ...

    @property
    def content_length(self) -> int | None: ...

    @property
    def headers(self) -> Mapping[str, str]: ...

    def close(self) -> None: ...


class FileAsyncIterable:
    def __init__(self, file: FileProto, chunk_size: int = MB5) -> None:
        self._file = file
        self._chunk_size = chunk_size

    @property
    def chunk_size(self) -> int:
        return self._chunk_size

    def __aiter__(self) -> Self:
        return self

    async def __anext__(self) -> bytes:
        chunk = await self._file.read(self._chunk_size)
        if not chunk:
            raise StopAsyncIteration
        return chunk


class FileDownloadStream(FileDownloadStreamProto):
    def __init__(self, response: ResponseStreamProto, chunk_size: int = MB5) -> None:
        self._response = response
        self._chunk_size = chunk_size
        self._iterator: AsyncIterator[bytes] | None = None
        self._closed = False

    @property
    def content_type(self) -> str | None:
        return self._response.content_type or self._response.headers.get("Content-Type")

    @property
    def content_length(self) -> int | None:
        return self._response.content_length

    def __aiter__(self) -> Self:
        if self._iterator is None:
            self._iterator = self._response.content.iter_chunked(self._chunk_size)
        return self

    async def __anext__(self) -> bytes:
        if self._iterator is None:
            self._iterator = self._response.content.iter_chunked(self._chunk_size)
        try:
            return await self._iterator.__anext__()
        except StopAsyncIteration:
            raise
        except Exception as e:
            raise S3Error(f"Error on download stream read: {e}") from e

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._response.close()


@dataclass(slots=True, frozen=True)
class UploadPartResponse:
    e_tag: str
    part_number: int

    def to_dict(self) -> dict[str, Any]:
        return {"ETag": self.e_tag, "PartNumber": self.part_number}
