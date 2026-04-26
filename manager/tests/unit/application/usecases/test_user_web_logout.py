from unittest.mock import AsyncMock, Mock

from manager.application.usecases import UserWebLogoutUsecase


async def test_user_web_logout_deletes_session_and_commits() -> None:
    # Arrange
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    user_session_repository = Mock()
    user_session_repository.delete_by_token = AsyncMock()

    usecase = UserWebLogoutUsecase(
        tm=tm,
        user_session_repository=user_session_repository,
    )

    # Act
    await usecase.execute(token="token")

    # Assert
    user_session_repository.delete_by_token.assert_awaited_once_with(
        tx=tx,
        token="token",
    )
    tx.commit.assert_awaited_once()
