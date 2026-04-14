from typing import Protocol

from common.application import schemas
from common.domain import enums


class FileAnalyzerProto(Protocol):
    def analyze(
        self,
        file_path: str,
        analysis_type: enums.FileAnalysisType,
    ) -> schemas.FileAnalysisResultUnion: ...
