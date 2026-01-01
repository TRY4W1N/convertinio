from typing import cast

from structlog import get_logger as _get_logger
from structlog.stdlib import BoundLogger


def get_logger() -> BoundLogger:
    return cast(BoundLogger, _get_logger())
