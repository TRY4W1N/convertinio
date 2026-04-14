import uuid
from typing import Protocol

from common.application import schemas
from common.domain import enums as common_enums
from pglib.txmanager.proto import TransactionProto

from manager.application import dto
from manager.domain import enums, models, types


class TaskRepositoryProto(Protocol):
    async def create_task(
        self, tx: TransactionProto, obj: dto.TaskCreateDTO
    ) -> models.Task: ...

    async def get_task(self, tx: TransactionProto, id: types.TaskID) -> models.Task: ...

    async def list_tasks_by_user(
        self,
        tx: TransactionProto,
        user_id: types.UserID,
        limit: int,
    ) -> list[dto.TaskListItemDTO]: ...

    async def set_task_status(
        self,
        tx: TransactionProto,
        obj: dto.TaskUpdateStatusDTO,
    ) -> dto.TaskStatusDTO: ...

    async def set_task_status_bulk(
        self, tx: TransactionProto, obj: dto.TaskUpdateStatusManyDTO
    ) -> None: ...

    async def update_task_params(
        self, tx: TransactionProto, obj: dto.TaskUpdateParamsDTO
    ) -> models.Task: ...

    async def create_task_file(
        self, tx: TransactionProto, obj: dto.TaskFileCreateStorageDTO
    ) -> models.TaskFile: ...

    async def list_task_files_by_task(
        self, tx: TransactionProto, task_id: types.TaskID
    ) -> list[models.TaskFile]: ...

    async def get_task_file_by_task_and_file(
        self,
        tx: TransactionProto,
        task_id: types.TaskID,
        file_id: uuid.UUID,
    ) -> models.TaskFile: ...

    async def get_task_file_analysis(
        self,
        tx: TransactionProto,
        task_file_id: uuid.UUID,
        analysis_type: common_enums.FileAnalysisType,
    ) -> models.TaskFileAnalysis: ...

    async def create_task_file_analysis(
        self,
        tx: TransactionProto,
        obj: dto.TaskFileAnalysisCreateDTO,
    ) -> tuple[models.TaskFileAnalysis, bool]: ...

    async def update_task_file_analysis(
        self,
        tx: TransactionProto,
        obj: dto.TaskFileAnalysisUpdateDTO,
    ) -> models.TaskFileAnalysis: ...

    async def list_task_file_analyses_for_processing(
        self,
        tx: TransactionProto,
        status: common_enums.FileAnalysisStatus,
    ) -> list[schemas.FileAnalysisProcessingSchema]: ...

    async def create_task_result(
        self, tx: TransactionProto, obj: dto.TaskResultCreateDTO
    ) -> models.TaskResult: ...

    async def list_task_results_by_task(
        self, tx: TransactionProto, task_id: types.TaskID
    ) -> list[models.TaskResult]: ...

    async def get_task_result_by_id(
        self,
        tx: TransactionProto,
        task_id: types.TaskID,
        result_id: uuid.UUID,
    ) -> models.TaskResult: ...

    async def create_task_result_delivery(
        self, tx: TransactionProto, obj: dto.TaskResultDeliveryCreateDTO
    ) -> models.TaskResultDelivery: ...

    async def list_task_result_deliveries(
        self,
        tx: TransactionProto,
        channel: enums.TaskResultDeliveryChannel,
        status: enums.TaskResultDeliveryStatus,
    ) -> list[dto.TaskResultDeliveryDTO]: ...

    async def set_task_result_deliveries_status(
        self, tx: TransactionProto, obj: dto.TaskResultDeliveryUpdateStatusDTO
    ) -> None: ...

    async def list_task_ids_by_status(
        self, tx: TransactionProto, status: common_enums.TaskStatus
    ) -> list[types.TaskID]: ...

    async def list_tasks_for_processing(
        self, tx: TransactionProto, status: common_enums.TaskStatus
    ) -> list[schemas.TaskProcessingSchema]: ...
