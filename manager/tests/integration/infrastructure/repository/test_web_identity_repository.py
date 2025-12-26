import pytest
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports
from manager.domain import enums


async def test_get_identity_by_email(
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
    web_identity_repository: ports.WebIdentityRepositoryProto,
) -> None:
    # Arrange
    async with tm.begin() as tx:
        user = await user_repository.create(
            tx=tx.to_type(), provider=enums.IdentityProvider.WEB
        )
        await tx.commit()
    obj = dto.WebIdentityCreateDTO(
        user_id=user.id,
        email="user@example.com",
        password_hash="hash",
    )
    async with tm.begin() as tx:
        await web_identity_repository.create(tx=tx.to_type(), obj=obj)
        await tx.commit()

    # Act
    async with tm.begin() as tx:
        result = await web_identity_repository.get_by_email(
            tx=tx.to_type(), email=obj.email
        )

    # Assert
    assert result.user_id == user.id
    assert result.email == obj.email


async def test_get_identity_missing_raises_not_found(
    tm: TransactionManagerProto,
    web_identity_repository: ports.WebIdentityRepositoryProto,
) -> None:
    # Arrange
    email = "missing@example.com"

    # Act / Assert
    async with tm.begin() as tx:
        with pytest.raises(errors.NotFoundError):
            await web_identity_repository.get_by_email(tx=tx.to_type(), email=email)
