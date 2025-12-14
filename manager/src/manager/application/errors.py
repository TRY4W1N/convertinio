import uuid


class TaskRepositoryError(Exception): ...


class UserRepositoryError(Exception): ...


class TaskPublisherError(Exception): ...


class NotFoundError(Exception):
    @classmethod
    def from_id(cls, id: uuid.UUID) -> "NotFoundError":
        return NotFoundError(f"Entity not found with id = {id}")


class InvalidOperationError(Exception): ...
