from pglib.txmanager import TransactionNoReturnError
from pglib.txmanager.proto import TransactionProto

from manager.domain import models, types


class AuthorizationService:
    async def is_owner_task(
        self,
        tx: TransactionProto,
        user_identity: models.UserIdentity,
        task_id: types.TaskID,
    ) -> bool:
        query = """
        SELECT user_id
        FROM tasks
        WHERE id = $1
        """
        try:
            result = await tx.fetch_row_one(query, task_id)
        except TransactionNoReturnError:
            return False

        task_user_id: types.UserID = result.get("user_id")
        return task_user_id == user_identity.id
