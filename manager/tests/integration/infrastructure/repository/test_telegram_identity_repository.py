import pytest
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports


async def test_create_identity_for_telegram(
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
    telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
) -> None:
    # Arrange
    async with tm.begin() as tx:
        user = await user_repository.create(tx=tx.to_type())
        await tx.commit()
    obj = dto.TelegramIdentityCreateDTO(
        user_id=user.id,
        telegram_user_id=777,
        username="tg_user",
    )

    # Act
    async with tm.begin() as tx:
        result = await telegram_identity_repository.create(tx=tx.to_type(), obj=obj)
        await tx.commit()

    # Assert
    assert result.user_id == user.id
    assert result.telegram_user_id == obj.telegram_user_id
    assert result.username == obj.username


async def test_create_identity_duplicate_telegram_id_raises_error(
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
    telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
) -> None:
    # Arrange
    async with tm.begin() as tx:
        user = await user_repository.create(tx=tx.to_type())
        await tx.commit()
    obj = dto.TelegramIdentityCreateDTO(
        user_id=user.id,
        telegram_user_id=888,
        username="tg_user",
    )
    async with tm.begin() as tx:
        await telegram_identity_repository.create(tx=tx.to_type(), obj=obj)
        await tx.commit()

    # Act / Assert
    async with tm.begin() as tx:
        with pytest.raises(errors.UserAlreadyExistsError):
            await telegram_identity_repository.create(tx=tx.to_type(), obj=obj)


async def test_get_identity_by_telegram_user_id(
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
    telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
) -> None:
    # Arrange
    async with tm.begin() as tx:
        user = await user_repository.create(tx=tx.to_type())
        await tx.commit()
    obj = dto.TelegramIdentityCreateDTO(
        user_id=user.id,
        telegram_user_id=999,
        username="tg_user",
    )
    async with tm.begin() as tx:
        await telegram_identity_repository.create(tx=tx.to_type(), obj=obj)
        await tx.commit()

    # Act
    async with tm.begin() as tx:
        result = await telegram_identity_repository.get_by_telegram_user_id(
            tx=tx.to_type(), telegram_user_id=obj.telegram_user_id
        )

    # Assert
    assert result.user_id == user.id
    assert result.telegram_user_id == obj.telegram_user_id


async def test_get_identity_by_user_id(
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
    telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
) -> None:
    # Arrange
    async with tm.begin() as tx:
        user = await user_repository.create(tx=tx.to_type())
        await tx.commit()
    obj = dto.TelegramIdentityCreateDTO(
        user_id=user.id,
        telegram_user_id=1001,
        username="tg_user",
    )
    async with tm.begin() as tx:
        await telegram_identity_repository.create(tx=tx.to_type(), obj=obj)
        await tx.commit()

    # Act
    async with tm.begin() as tx:
        result = await telegram_identity_repository.get_by_user_id(
            tx=tx.to_type(), user_id=user.id
        )

    # Assert
    assert result.user_id == user.id
    assert result.telegram_user_id == obj.telegram_user_id
