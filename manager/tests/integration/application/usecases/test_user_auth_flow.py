import pytest
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports
from manager.application.usecases import (
    UserGetTelegramIdentityUsecase,
    UserGetWebIdentityBySessionUsecase,
    UserRegisterTelegramUsecase,
    UserRegisterWebUsecase,
    UserWebLoginUsecase,
    UserWebLogoutUsecase,
)
from manager.application.usecases.config import UsecaseConfig
from manager.infrastructure.security import PBKDF2PasswordHasher


async def test_user_register_telegram_and_get_identity(
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
    telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
) -> None:
    # Arrange
    register_usecase = UserRegisterTelegramUsecase(
        tm=tm,
        user_repository=user_repository,
        telegram_identity_repository=telegram_identity_repository,
    )
    get_usecase = UserGetTelegramIdentityUsecase(
        tm=tm, telegram_identity_repository=telegram_identity_repository
    )
    obj = dto.UserRegisterTelegramDTO(telegram_user_id=1001, username="tg_user")

    # Act
    user = await register_usecase.execute(obj=obj)
    identity = await get_usecase.execute(telegram_user_id=obj.telegram_user_id)

    # Assert
    assert identity.user_id == user.id
    assert identity.telegram_user_id == obj.telegram_user_id
    assert identity.username == obj.username


async def test_user_register_web_and_authorize_by_session(
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
    web_identity_repository: ports.WebIdentityRepositoryProto,
    user_session_repository: ports.UserSessionRepositoryProto,
) -> None:
    # Arrange
    password_hasher = PBKDF2PasswordHasher()
    register_usecase = UserRegisterWebUsecase(
        tm=tm,
        user_repository=user_repository,
        web_identity_repository=web_identity_repository,
        password_hasher=password_hasher,
    )
    login_usecase = UserWebLoginUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
        user_session_repository=user_session_repository,
        config=UsecaseConfig(),
    )
    auth_usecase = UserGetWebIdentityBySessionUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
        user_session_repository=user_session_repository,
    )
    obj = dto.UserRegisterWebDTO(email="user@example.com", password="secret")

    # Act
    user = await register_usecase.execute(obj=obj)
    login_result = await login_usecase.execute(email=obj.email, password=obj.password)
    identity = await auth_usecase.execute(token=login_result.token)

    # Assert
    assert identity.user_id == user.id
    assert identity.email == obj.email


async def test_user_web_logout_invalidates_current_session(
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
    web_identity_repository: ports.WebIdentityRepositoryProto,
    user_session_repository: ports.UserSessionRepositoryProto,
) -> None:
    # Arrange
    password_hasher = PBKDF2PasswordHasher()
    register_usecase = UserRegisterWebUsecase(
        tm=tm,
        user_repository=user_repository,
        web_identity_repository=web_identity_repository,
        password_hasher=password_hasher,
    )
    login_usecase = UserWebLoginUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
        user_session_repository=user_session_repository,
        config=UsecaseConfig(),
    )
    logout_usecase = UserWebLogoutUsecase(
        tm=tm,
        user_session_repository=user_session_repository,
    )
    auth_usecase = UserGetWebIdentityBySessionUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
        user_session_repository=user_session_repository,
    )
    obj = dto.UserRegisterWebDTO(email="logout@example.com", password="secret")

    # Act
    await register_usecase.execute(obj=obj)
    login_result = await login_usecase.execute(email=obj.email, password=obj.password)
    await logout_usecase.execute(token=login_result.token)

    # Assert
    with pytest.raises(errors.NotFoundError):
        await auth_usecase.execute(token=login_result.token)
