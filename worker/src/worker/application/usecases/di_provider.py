from dishka import Provider, Scope, provide
from s3lib.proto import S3StorageProto

from worker.src.worker.application import ports
from worker.src.worker.application.usecases.processing_usecase import ProcessingUsecase


class UsecaseProvider(Provider):
    @provide(scope=Scope.APP)
    def task_create(
        self,
        video_processor: ports.VideoProcessorProto,
        task_notifier: ports.TaskNotifierProto,
        file_storage: S3StorageProto,
    ) -> ProcessingUsecase:
        return ProcessingUsecase(
            video_processor=video_processor,
            task_notifier=task_notifier,
            file_storage=file_storage,
        )
