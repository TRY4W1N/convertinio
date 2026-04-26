import uuid
from collections.abc import Mapping
from typing import Any

from common.application import types as common_types
from common.domain import dto as common_dto
from common.domain import enums
from pglib.txmanager.proto import TransactionProto

from manager.application import errors, ports
from manager.domain import types


def normalize_task_params(
    *,
    task_type: enums.TaskType,
    params: Mapping[str, Any],
) -> common_types.ParamMap:
    match task_type:
        case enums.TaskType.SUBTITLING:
            return _normalize_subtitling_params(params)
        case enums.TaskType.COMPRESSION:
            return _normalize_compression_params(params)
        case enums.TaskType.CONVERTATION:
            return _normalize_convertation_params(params)
        case enums.TaskType.VIDEO_JOINING:
            return _normalize_joining_params(params)
        case enums.TaskType.VIDEO_CUTTING:
            return _normalize_cutting_params(params)
        case _:
            raise errors.InvalidTaskParamsError(
                f"Unsupported task type: {task_type.value}"
            )


def _normalize_subtitling_params(params: Mapping[str, Any]) -> common_types.ParamMap:
    _ensure_keys(params, {"font_size"})
    font_size = params.get("font_size")
    if isinstance(font_size, bool) or not isinstance(font_size, int):
        raise errors.InvalidTaskParamsError("font_size must be an integer")
    try:
        result = common_dto.TaskSubtitlingParamsDTO(font_size=font_size)
    except (TypeError, ValueError) as exc:
        raise errors.InvalidTaskParamsError(str(exc)) from exc
    return {"font_size": result.font_size}


def _normalize_compression_params(params: Mapping[str, Any]) -> common_types.ParamMap:
    _ensure_keys(params, {"level"})
    raw_level = params.get("level")
    if not isinstance(raw_level, str):
        raise errors.InvalidTaskParamsError("level must be a string")
    try:
        level = enums.CompressLevel[raw_level.upper()]
        result = common_dto.TaskCompressionParamsDTO(level=level)
    except (KeyError, TypeError, ValueError) as exc:
        raise errors.InvalidTaskParamsError(
            "Invalid `level` param for compression task"
        ) from exc
    return {"level": result.level.value}


def _normalize_convertation_params(
    params: Mapping[str, Any],
) -> common_types.ParamMap:
    _ensure_keys(params, {"to_format"})
    raw_format = params.get("to_format")
    if not isinstance(raw_format, str):
        raise errors.InvalidTaskParamsError("to_format must be a string")
    try:
        video_format = enums.VideoFormat(raw_format.lower())
        result = common_dto.TaskConvertationParamsDTO(to_format=video_format)
    except (TypeError, ValueError) as exc:
        raise errors.InvalidTaskParamsError(
            "Invalid `to_format` param for convertation task"
        ) from exc
    return {"to_format": result.to_format.value}


def _normalize_joining_params(params: Mapping[str, Any]) -> common_types.ParamMap:
    _ensure_keys(params, set())
    return {}


def _normalize_cutting_params(params: Mapping[str, Any]) -> common_types.ParamMap:
    _ensure_keys(params, {"start_seconds", "end_seconds"})
    start_seconds = params.get("start_seconds")
    end_seconds = params.get("end_seconds")
    if isinstance(start_seconds, bool) or not isinstance(start_seconds, (int, float)):
        raise errors.InvalidTaskParamsError("start_seconds must be a number")
    if isinstance(end_seconds, bool) or not isinstance(end_seconds, (int, float)):
        raise errors.InvalidTaskParamsError("end_seconds must be a number")
    try:
        result = common_dto.TaskVideoCuttingParamsDTO(
            start_seconds=start_seconds,
            end_seconds=end_seconds,
        )
    except (TypeError, ValueError) as exc:
        raise errors.InvalidTaskParamsError(str(exc)) from exc
    return {
        "start_seconds": result.start_seconds,
        "end_seconds": result.end_seconds,
    }


def _ensure_keys(params: Mapping[str, Any], expected_keys: set[str]) -> None:
    extra_keys = set(params) - expected_keys
    missing_keys = expected_keys - set(params)
    if extra_keys:
        raise errors.InvalidTaskParamsError(
            f"Unexpected params: {', '.join(sorted(extra_keys))}"
        )
    if missing_keys:
        raise errors.InvalidTaskParamsError(
            f"Missing params: {', '.join(sorted(missing_keys))}"
        )


async def validate_cutting_task_params(
    *,
    tx: TransactionProto,
    task_id: types.TaskID,
    task_repository: ports.TaskRepositoryProto,
    params: Mapping[str, Any],
) -> None:
    files = await task_repository.list_task_files_by_task(tx=tx, task_id=task_id)
    video_files = [file for file in files if file.typeof == enums.FileType.VIDEO]
    if len(video_files) != 1 or len(files) != 1:
        raise errors.InvalidOperationError(
            "VIDEO_CUTTING task requires exactly one video file"
        )

    try:
        analysis = await task_repository.get_task_file_analysis(
            tx=tx,
            task_file_id=uuid.UUID(str(video_files[0].id)),
            analysis_type=enums.FileAnalysisType.MEDIA_INFO,
        )
    except errors.NotFoundError as exc:
        raise errors.InvalidOperationError(
            "VIDEO_CUTTING task requires successful file analysis"
        ) from exc
    if analysis.status != enums.FileAnalysisStatus.SUCCESS or analysis.payload is None:
        raise errors.InvalidOperationError(
            "VIDEO_CUTTING task requires successful file analysis"
        )

    duration_seconds = analysis.payload.duration_seconds
    if duration_seconds is None:
        raise errors.InvalidOperationError("Analyzed video duration is absent")
    if float(params["end_seconds"]) > duration_seconds:
        raise errors.InvalidTaskParamsError(
            "end_seconds must be less than or equal to video duration"
        )
