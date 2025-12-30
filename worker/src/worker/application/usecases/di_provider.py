import os

from dishka import Provider, Scope, provide
from s3lib.proto import S3StorageProto

from worker.application import ports
from worker.application.usecases.config import UsecaseConfig
from worker.application.usecases.processing_usecase_v1 import ProcessingUsecaseV1
from worker.application.usecases.processing_usecase_v2 import ProcessingUsecaseV2


class UsecaseProvider(Provider):
    @provide(scope=Scope.APP)
    def processing_usecase_v2(
        self,
        video_processor_v2: ports.VideoProcessorProtoV2,
        task_notifier: ports.TaskNotifierProto,
        file_storage: S3StorageProto,
    ) -> ProcessingUsecaseV2:
        config = UsecaseConfig(
            UPLOAD_RESULT_DIR_NAME=os.getenv("UPLOAD_RESULT_DIR_NAME", "result"),
            UPLOAD_RESULT_FILE_TTL=int(os.getenv("UPLOAD_RESULT_FILE_TTL", "172800")),
        )
        return ProcessingUsecaseV2(
            video_processor=video_processor_v2,
            task_notifier=task_notifier,
            file_storage=file_storage,
            upload_dir_name=config.UPLOAD_RESULT_DIR_NAME,
            upload_file_ttl=config.UPLOAD_RESULT_FILE_TTL,
        )

    @provide(scope=Scope.APP)
    def processing_usecase_v1(
        self,
        video_processor_v1: ports.VideoProcessorProtoV1,
        task_notifier: ports.TaskNotifierProto,
        file_storage: S3StorageProto,
    ) -> ProcessingUsecaseV1:
        return ProcessingUsecaseV1(
            video_processor=video_processor_v1,
            task_notifier=task_notifier,
            file_storage=file_storage,
        )
