import uuid
from datetime import datetime

from common.application import schemas as common_schemas
from common.application import types as common_types
from common.domain import enums
from pydantic import BaseModel, Field

from manager.application import dto
from manager.domain import models, types


class TaskCreateResponseSchema(BaseModel):
    id: types.TaskID
    user_id: types.UserID
    created_at: datetime

    @classmethod
    def from_model(cls, model: models.Task) -> "TaskCreateResponseSchema":
        return TaskCreateResponseSchema(
            id=model.id,
            user_id=model.user_id,
            created_at=model.created_at,
        )


class TaskCreateRequestSchema(BaseModel):
    type: enums.TaskType
    params: common_types.ParamMap

    def to_dto(self, user_id: types.UserID) -> dto.TaskCreateDTO:
        return dto.TaskCreateDTO(user_id=user_id, type=self.type, params=self.params)


class TaskGetResponseSchema(BaseModel):
    id: types.TaskID
    user_id: types.UserID
    type: enums.TaskType
    params: common_types.ParamMap
    status: enums.TaskStatus
    error: str | None
    msg: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_model(cls, model: models.Task) -> "TaskGetResponseSchema":
        return TaskGetResponseSchema(
            id=model.id,
            user_id=model.user_id,
            type=model.type,
            params=model.params,
            status=model.status,
            error=model.error,
            msg=model.msg,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class TaskUpdateParamsRequestSchema(BaseModel):
    params: common_types.ParamMap

    def to_dto(self, task_id: types.TaskID) -> dto.TaskUpdateParamsDTO:
        return dto.TaskUpdateParamsDTO(id=task_id, params=self.params)


class TaskListItemResponseSchema(BaseModel):
    id: types.TaskID
    type: enums.TaskType
    status: enums.TaskStatus
    error: str | None
    msg: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_dto(cls, obj: dto.TaskListItemDTO) -> "TaskListItemResponseSchema":
        return TaskListItemResponseSchema(
            id=obj.id,
            type=obj.type,
            status=obj.status,
            error=obj.error,
            msg=obj.msg,
            created_at=obj.created_at,
            updated_at=obj.updated_at,
        )


class TaskListResponseSchema(BaseModel):
    items: list[TaskListItemResponseSchema]

    @classmethod
    def from_dto_list(cls, items: list[dto.TaskListItemDTO]) -> "TaskListResponseSchema":
        return TaskListResponseSchema(
            items=[TaskListItemResponseSchema.from_dto(item) for item in items]
        )


class TaskResultItemSchema(BaseModel):
    id: uuid.UUID
    filename: str
    download_url: str

    @classmethod
    def from_model(
        cls,
        model: models.TaskResult,
        api_prefix: str,
    ) -> "TaskResultItemSchema":
        return TaskResultItemSchema(
            id=model.id,
            filename=model.filename,
            download_url=f"{api_prefix}/task/{model.task_id}/results/{model.id}",
        )


class TaskResultListResponseSchema(BaseModel):
    items: list[TaskResultItemSchema]

    @classmethod
    def from_models(
        cls,
        models_list: list[models.TaskResult],
        api_prefix: str,
    ) -> "TaskResultListResponseSchema":
        return TaskResultListResponseSchema(
            items=[
                TaskResultItemSchema.from_model(item, api_prefix=api_prefix)
                for item in models_list
            ]
        )


class TaskFileUploadRequestSchema(BaseModel):
    typeof: enums.FileType

    def to_dto(
        self,
        task_id: types.TaskID,
        filename: str | None,
    ) -> dto.TaskFileCreateDTO:
        return dto.TaskFileCreateDTO(
            task_id=task_id,
            typeof=self.typeof,
            filename=filename,
        )


class TaskFileUploadResponseSchema(BaseModel):
    id: uuid.UUID
    task_id: types.TaskID
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_model(cls, model: models.TaskFile) -> "TaskFileUploadResponseSchema":
        return TaskFileUploadResponseSchema(
            id=model.id,
            task_id=model.task_id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class TaskFileItemSchema(BaseModel):
    id: uuid.UUID
    task_id: types.TaskID
    typeof: enums.FileType
    filename: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_model(cls, model: models.TaskFile) -> "TaskFileItemSchema":
        return TaskFileItemSchema(
            id=model.id,
            task_id=model.task_id,
            typeof=model.typeof,
            filename=model.filename,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class TaskFileListResponseSchema(BaseModel):
    items: list[TaskFileItemSchema]

    @classmethod
    def from_models(
        cls, models_list: list[models.TaskFile]
    ) -> "TaskFileListResponseSchema":
        return TaskFileListResponseSchema(
            items=[TaskFileItemSchema.from_model(item) for item in models_list]
        )


class TaskFileUploadTelegramItemSchema(BaseModel):
    file_type: enums.FileType
    file_id: str
    filename: str | None = None

    def to_dto(self) -> dto.TaskFileUploadTelegramItemDTO:
        return dto.TaskFileUploadTelegramItemDTO(
            file_id=self.file_id,
            typeof=self.file_type,
            filename=self.filename,
        )


class TaskFileUploadTelegramRequestSchema(BaseModel):
    files: list[TaskFileUploadTelegramItemSchema] = Field(min_length=1)

    def to_dto(self, task_id: types.TaskID) -> dto.TaskFileUploadTelegramDTO:
        return dto.TaskFileUploadTelegramDTO(
            task_id=task_id, files=[item.to_dto() for item in self.files]
        )


class TaskFileUploadTelegramResponseSchema(BaseModel):
    files: list[TaskFileUploadResponseSchema]

    @classmethod
    def from_models(
        cls, models_list: list[models.TaskFile]
    ) -> "TaskFileUploadTelegramResponseSchema":
        return TaskFileUploadTelegramResponseSchema(
            files=[TaskFileUploadResponseSchema.from_model(item) for item in models_list]
        )


class TaskMarkReadyResponseSchema(BaseModel):
    id: types.TaskID
    user_id: types.UserID
    status: enums.TaskStatus

    @classmethod
    def from_dto(cls, obj: dto.TaskStatusDTO) -> "TaskMarkReadyResponseSchema":
        return TaskMarkReadyResponseSchema(
            id=obj.id, user_id=obj.user_id, status=obj.status
        )


class TaskMarkRejectResponseSchema(BaseModel):
    id: types.TaskID
    user_id: types.UserID
    status: enums.TaskStatus

    @classmethod
    def from_dto(cls, obj: dto.TaskStatusDTO) -> "TaskMarkRejectResponseSchema":
        return TaskMarkRejectResponseSchema(
            id=obj.id, user_id=obj.user_id, status=obj.status
        )


class TaskFileAnalysisRequestSchema(BaseModel):
    analysis_type: enums.FileAnalysisType


class TaskFileAnalysisResponseSchema(BaseModel):
    task_id: types.TaskID
    file_id: uuid.UUID
    file_type: enums.FileType
    analysis_type: enums.FileAnalysisType
    status: enums.FileAnalysisStatus
    error: str | None
    msg: str | None
    result: common_schemas.VideoFileAnalysisResultSchema | None = None

    @classmethod
    def from_model(
        cls,
        model: models.TaskFileAnalysis,
    ) -> "TaskFileAnalysisResponseSchema":
        return TaskFileAnalysisResponseSchema(
            task_id=model.task_id,
            file_id=model.file_id,
            file_type=model.file_type,
            analysis_type=model.analysis_type,
            status=model.status,
            error=model.error,
            msg=model.msg,
            result=model.payload,
        )
