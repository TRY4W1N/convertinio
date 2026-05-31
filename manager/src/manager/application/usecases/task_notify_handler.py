import os

from common.application import schemas
from common.domain import enums as common_enums
from logs import get_logger
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports
from manager.domain import enums, models, types

logger = get_logger()


class TaskNotifyHandleUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository
        self.telegram_identity_repository = telegram_identity_repository

    async def execute(self, obj: schemas.TaskNotifyResult) -> None:
        result_path = self._extract_result_path(obj.result)
        logger.info(
            "Handle notify message",
            task_id=str(obj.id),
            task_type=obj.type.name,
            status=obj.status.name,
            error=obj.error,
            msg=obj.msg,
            result_path=result_path,
            has_result=obj.result is not None,
        )
        update_obj = dto.TaskUpdateStatusDTO(
            id=types.TaskID(obj.id),
            status=obj.status,
            error=obj.error,
            msg=obj.msg,
        )

        async with self.tm.begin() as tx:
            update_result = await self.task_repository.set_task_status(
                tx=tx.to_type(), obj=update_obj
            )
            if result_path is not None:
                logger.info(
                    "Create task result from notify",
                    task_id=str(obj.id),
                    result_path=result_path,
                )
                files = await self.task_repository.list_task_files_by_task(
                    tx=tx.to_type(),
                    task_id=types.TaskID(obj.id),
                )
                task_result = await self.task_repository.create_task_result(
                    tx=tx.to_type(),
                    obj=dto.TaskResultCreateDTO(
                        task_id=types.TaskID(obj.id),
                        path=result_path,
                        filename=self._build_result_filename(
                            source_filename=self._extract_source_filename(files),
                            result_path=result_path,
                        ),
                    ),
                )
                logger.info(
                    "Created task result from notify",
                    task_id=str(obj.id),
                    task_result_id=str(task_result.id),
                    result_path=result_path,
                    result_filename=task_result.filename,
                )
                try:
                    await self.telegram_identity_repository.get_by_user_id(
                        tx=tx.to_type(),
                        user_id=update_result.user_id,
                    )
                except errors.NotFoundError:
                    pass
                else:
                    await self.task_repository.create_task_result_delivery(
                        tx=tx.to_type(),
                        obj=dto.TaskResultDeliveryCreateDTO(
                            task_result_id=task_result.id,
                            channel=enums.TaskResultDeliveryChannel.TELEGRAM,
                        ),
                    )
            await tx.commit()

        if update_result.status == common_enums.TaskStatus.ERROR:
            logger.error(
                "Handle task error: %s",
                obj.msg,
                task_id=str(update_result.id),
                status=update_result.status.name,
                error=obj.error,
                msg=obj.msg,
            )
            return
        logger.info(
            "Task update status",
            task_id=str(update_result.id),
            status=update_result.status.name,
        )

    @staticmethod
    def _extract_result_path(
        result: schemas.TaskNotifyResultUnion | None,
    ) -> str | None:
        if result is None:
            return None
        return result.video_path

    @staticmethod
    def _extract_source_filename(files: list[models.TaskFile]) -> str | None:
        for file in files:
            if file.typeof == common_enums.FileType.VIDEO:
                return file.filename
        return None

    @staticmethod
    def _build_result_filename(source_filename: str | None, result_path: str) -> str:
        result_basename = os.path.basename(result_path) or "result"
        result_stem, result_ext = os.path.splitext(result_basename)

        if source_filename:
            source_basename = source_filename.replace("\\", "/").rsplit("/", 1)[-1]
        else:
            source_basename = result_basename

        source_stem, _source_ext = os.path.splitext(source_basename)
        stem = source_stem or result_stem or "result"
        ext = result_ext or _source_ext
        return f"{stem}_result{ext}"
