import logging
import sys
from collections.abc import Callable
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

import orjson
import structlog
from pydantic import Field
from pydantic_settings import BaseSettings


class LogConfig(BaseSettings):
    service_name: str = Field(default="service", alias="SERVICE_NAME")
    level: str = Field("INFO", alias="LOG_LEVEL")
    enable_json_format_log: bool = Field(default=True, alias="LOG_JSON_FORMAT")
    enable_file_log: bool = Field(default=False, alias="LOG_FILE")
    file_size_mb: int = 10
    max_files: int = 5

    @property
    def filename(self) -> str:
        return f"{self.service_name}.log"

    @property
    def file_size_bytes(self) -> int:
        return self.file_size_mb * 1024 * 1024


class _ColorMessageFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:  # noqa: D401
        if hasattr(record, "color_message"):
            delattr(record, "color_message")
        return True


def _default_serializer(obj: Any) -> Any:  # noqa: ANN401
    try:
        return str(obj)
    except TypeError:
        return repr(obj)


def orjson_serializer(data: Any, default: Any) -> str:  # noqa: ANN401
    return orjson.dumps(data, default=_default_serializer).decode("utf-8")


ProcessorType = Callable[
    [structlog.types.WrappedLogger, str, structlog.types.EventDict], str | bytes
]


def get_render_processor(
    render_json_logs: bool = False,
    serializer: Callable[..., str | bytes] = orjson_serializer,
    colors: bool = True,
) -> ProcessorType:
    if render_json_logs:
        return structlog.processors.JSONRenderer(serializer=serializer)
    return structlog.dev.ConsoleRenderer(colors=colors)


def configure_logging() -> structlog.BoundLogger:
    config = LogConfig()
    common_processors = (
        structlog.processors.format_exc_info,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.ExtraAdder(),
        structlog.dev.set_exc_info,
        structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S.%fZ"),
        structlog.processors.CallsiteParameterAdder(
            (
                structlog.processors.CallsiteParameter.FUNC_NAME,
                structlog.processors.CallsiteParameter.LINENO,
                structlog.processors.CallsiteParameter.FILENAME,
            )
        ),
    )
    if config.enable_json_format_log:
        common_processors = common_processors + (structlog.processors.dict_tracebacks,)  # type: ignore
    structlog_processors = (
        structlog.processors.StackInfoRenderer(),
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.UnicodeDecoder(),
        structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
    )
    logging_processors = (structlog.stdlib.ProcessorFormatter.remove_processors_meta,)
    logging_console_processors = (
        *logging_processors,
        get_render_processor(
            render_json_logs=config.enable_json_format_log, colors=True
        ),
    )
    logging_file_processors = (
        *logging_processors,
        get_render_processor(
            render_json_logs=config.enable_json_format_log, colors=False
        ),
    )

    handler = logging.StreamHandler()
    handler.set_name("default")
    handler.setLevel(config.level)
    handler.addFilter(_ColorMessageFilter())
    console_formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=common_processors,
        processors=logging_console_processors,
    )
    handler.setFormatter(console_formatter)
    handlers = [handler]

    if config.enable_file_log:
        log_path = Path(sys.path[0]) / "logs" / config.filename
        log_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = RotatingFileHandler(
            log_path,
            backupCount=config.max_files,
            maxBytes=config.file_size_bytes,
        )
        file_handler.set_name("file")
        file_handler.setLevel(config.level)
        file_handler.addFilter(_ColorMessageFilter())
        file_formatter = structlog.stdlib.ProcessorFormatter(
            foreign_pre_chain=common_processors,
            processors=logging_file_processors,
        )
        file_handler.setFormatter(file_formatter)
        handlers.append(file_handler)  # type: ignore[arg-type]

    logging.basicConfig(handlers=handlers, level=config.level)
    structlog.configure(
        processors=common_processors + structlog_processors,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    return structlog.get_logger()  # type: ignore[no-any-return]


GRANIAN_LOG_FORMAT = (
    '%(addr)s - "%(method)s %(path)s %(protocol)s" %(status)d %(dt_ms).3fms'
)


def configure_granian(service_name: str) -> None:
    getattr(logging.getLogger(), service_name).loggerDict.clear()
    logging.getLogger("_granian").propagate = True
    logging.getLogger("granian.access").propagate = True


def configure_uvicorn() -> None:
    uvicorn_loggers = (
        logging.getLogger("uvicorn"),
        logging.getLogger("uvicorn.error"),
        logging.getLogger("uvicorn.access"),
    )
    for logger in uvicorn_loggers:
        logger.handlers.clear()
        logger.propagate = True
