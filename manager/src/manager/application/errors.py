import uuid

from manager.domain import types


class TaskRepositoryError(Exception): ...


class UserRepositoryError(Exception): ...


class UserAlreadyExistsError(Exception): ...


class TaskPublisherError(Exception): ...


class TelegramFileError(Exception): ...


class TelegramFileTooLargeError(Exception): ...


class TelegramNotifyError(Exception): ...


class NotFoundError(Exception):
    @classmethod
    def from_id(
        cls,
        id: types.TaskID | types.UserID | uuid.UUID | int | str,
    ) -> "NotFoundError":
        return NotFoundError(f"Entity not found with id = {id}")


class InvalidOperationError(Exception): ...


class AnalysisUnsupportedFileTypeError(Exception): ...


class InvalidTaskParamsError(Exception): ...


class InvalidCredentialsError(Exception): ...


class ResultNotReadyError(Exception): ...


class ResultUnavailableError(Exception): ...
