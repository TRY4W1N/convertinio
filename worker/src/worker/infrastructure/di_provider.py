from collections.abc import AsyncIterable

from common.broker import (
    QUEUE_FILE_ANALYSIS_NOTIFY,
    QUEUE_FILE_ANALYSIS_PROCESSING,
    QUEUE_TASK_NOTIFY,
    QUEUE_TASK_PROCESSING,
    ROOT_EXCHANGE,
)
from common.domain.const.task_params import DEFAULT_BLUR_STRENGTH
from dishka import Provider, Scope, provide
from logs import get_logger
from rmqlib import RMQBroker, RMQConfig
from s3lib import RustFSClient, S3Config
from s3lib.proto import S3StorageProto

from worker.application import ports
from worker.infrastructure.broker.file_analysis_notifier import FileAnalysisNotifierRMQ
from worker.infrastructure.broker.task_notifier import TaskNotifierRMQ
from worker.infrastructure.file_analyzer import FileAnalyzerFFprobe
from worker.infrastructure.video_processor_v1.processor import VideoProcessorFFmpegV1
from worker.infrastructure.video_processor_v2.join_video_processor import (
    JoinOperationProcessor,
)
from worker.infrastructure.video_processor_v2.processor import VideoProcessorFFmpegV2

logger = get_logger()


class InfrastructureProvider(Provider):
    @provide(scope=Scope.APP)
    def s3_config(self) -> S3Config:
        return S3Config()

    @provide(scope=Scope.APP)
    def broker_config(self) -> RMQConfig:
        return RMQConfig()

    @provide(scope=Scope.APP)
    def broker(self, broker_config: RMQConfig) -> RMQBroker:
        return RMQBroker(
            logger=logger,  # type: ignore[arg-type]
            config=broker_config,
            exchange=ROOT_EXCHANGE,
            queues=[
                QUEUE_TASK_NOTIFY,
                QUEUE_TASK_PROCESSING,
                QUEUE_FILE_ANALYSIS_PROCESSING,
                QUEUE_FILE_ANALYSIS_NOTIFY,
            ],
        )

    @provide(scope=Scope.APP)
    async def file_storage(self, s3_config: S3Config) -> AsyncIterable[S3StorageProto]:
        client = RustFSClient(config=s3_config)
        try:
            yield client
        finally:
            await client.close()

    @provide(scope=Scope.APP)
    def task_notifier(self, broker: RMQBroker) -> ports.TaskNotifierProto:
        publisher = broker.get_publisher(queue=QUEUE_TASK_NOTIFY)
        return TaskNotifierRMQ(publisher=publisher)

    @provide(scope=Scope.APP)
    def file_analysis_notifier(
        self, broker: RMQBroker
    ) -> ports.FileAnalysisNotifierProto:
        publisher = broker.get_publisher(queue=QUEUE_FILE_ANALYSIS_NOTIFY)
        return FileAnalysisNotifierRMQ(publisher=publisher)

    @provide(scope=Scope.APP)
    def file_analyzer(self) -> ports.FileAnalyzerProto:
        return FileAnalyzerFFprobe()

    @provide(scope=Scope.APP)
    def video_processor_v1(self) -> ports.VideoProcessorProtoV1:
        return VideoProcessorFFmpegV1()

    @provide(scope=Scope.APP)
    def join_operation_processor(self) -> JoinOperationProcessor:
        return JoinOperationProcessor(blur_strength=DEFAULT_BLUR_STRENGTH)

    @provide(scope=Scope.APP)
    def video_processor_v2(
        self, join_operation_processor: JoinOperationProcessor
    ) -> ports.VideoProcessorProtoV2:
        return VideoProcessorFFmpegV2(join_processor=join_operation_processor)
