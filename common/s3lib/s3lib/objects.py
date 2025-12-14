from dataclasses import dataclass
from typing import Any, Self

from s3lib.const import MB5
from s3lib.proto import FileProto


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


@dataclass(slots=True, frozen=True)
class UploadPartResponse:
    e_tag: str
    part_number: int

    def to_dict(self) -> dict[str, Any]:
        return {"ETag": self.e_tag, "PartNumber": self.part_number}
