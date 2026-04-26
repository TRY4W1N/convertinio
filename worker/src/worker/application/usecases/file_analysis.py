import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from common.application import schemas
from common.domain import enums
from logs import get_logger
from s3lib.proto import S3StorageProto

from worker.application import ports

logger = get_logger()

_ERROR_CODE_UNSUPPORTED_FILE_TYPE = "analysis_unsupported_file_type"
_ERROR_CODE_UNSUPPORTED_ANALYSIS_TYPE = "analysis_unsupported_type"
_ERROR_CODE_ANALYSIS_PROCESSING_ERROR = "analysis_processing_error"


class FileAnalysisUsecase:
    def __init__(
        self,
        file_analyzer: ports.FileAnalyzerProto,
        file_analysis_notifier: ports.FileAnalysisNotifierProto,
        file_storage: S3StorageProto,
    ) -> None:
        self.file_analyzer = file_analyzer
        self.file_analysis_notifier = file_analysis_notifier
        self.file_storage = file_storage

    async def execute(self, obj: schemas.FileAnalysisProcessingSchema) -> None:
        if obj.file_type != enums.FileType.VIDEO:
            await self._notify_error(
                obj=obj,
                error=_ERROR_CODE_UNSUPPORTED_FILE_TYPE,
                msg=f"Unsupported file type: {obj.file_type.value}",
            )
            return
        if obj.analysis_type != enums.FileAnalysisType.MEDIA_INFO:
            await self._notify_error(
                obj=obj,
                error=_ERROR_CODE_UNSUPPORTED_ANALYSIS_TYPE,
                msg=f"Unsupported analysis type: {obj.analysis_type.value}",
            )
            return

        temp_path: str | None = None
        try:
            await self.file_analysis_notifier.notify(
                message=schemas.FileAnalysisNotifySchema(
                    task_id=obj.task_id,
                    file_id=obj.file_id,
                    file_type=obj.file_type,
                    analysis_type=obj.analysis_type,
                    status=enums.FileAnalysisStatus.PROCESSING,
                )
            )
            file_bytes = await self.file_storage.download(obj.file_path)
            suffix = Path(obj.file_path).suffix or ".bin"
            with NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(file_bytes)
                temp_path = tmp.name

            result = self.file_analyzer.analyze(
                file_path=temp_path,
                analysis_type=obj.analysis_type,
            )
            await self.file_analysis_notifier.notify(
                message=schemas.FileAnalysisNotifySchema(
                    task_id=obj.task_id,
                    file_id=obj.file_id,
                    file_type=obj.file_type,
                    analysis_type=obj.analysis_type,
                    status=enums.FileAnalysisStatus.SUCCESS,
                    result=result,
                )
            )
        except Exception:
            logger.exception(
                "File analysis failed",
                task_id=str(obj.task_id),
                file_id=str(obj.file_id),
                analysis_type=obj.analysis_type.value,
            )
            await self._notify_error(
                obj=obj,
                error=_ERROR_CODE_ANALYSIS_PROCESSING_ERROR,
                msg="File analysis error",
            )
        finally:
            if temp_path is not None:
                try:
                    os.remove(temp_path)
                except FileNotFoundError:
                    pass

    async def _notify_error(
        self,
        obj: schemas.FileAnalysisProcessingSchema,
        error: str,
        msg: str,
    ) -> None:
        await self.file_analysis_notifier.notify(
            message=schemas.FileAnalysisNotifySchema(
                task_id=obj.task_id,
                file_id=obj.file_id,
                file_type=obj.file_type,
                analysis_type=obj.analysis_type,
                status=enums.FileAnalysisStatus.ERROR,
                error=error,
                msg=msg,
            )
        )
