from typing import Protocol

from pglib.txmanager.proto import TransactionProto

from manager.domain import models, types


class AuthorizationServiceProto(Protocol):
    async def is_owner_task(
        self,
        tx: TransactionProto,
        user_identity: models.UserIdentity,
        task_id: types.TaskID,
    ) -> bool: ...
