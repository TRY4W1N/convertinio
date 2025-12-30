from dataclasses import dataclass

from common.domain import enums


@dataclass(slots=True, frozen=True)
class FileUploadMetadataDTO:
    file_type: enums.FileType
    content_type: str | None = None
    ttl_seconds: int | None = None
