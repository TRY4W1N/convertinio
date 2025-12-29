from manager.infrastructure.security.password_hasher import PBKDF2PasswordHasher


def test_hash_password_returns_encoded_string() -> None:
    # Arrange
    hasher = PBKDF2PasswordHasher()

    # Act
    result = hasher.hash_password("secret")

    # Assert
    parts = result.split("$", 3)
    assert len(parts) == 4
    assert parts[0] == "pbkdf2_sha256"


def test_verify_password_matches_hash() -> None:
    # Arrange
    hasher = PBKDF2PasswordHasher()
    password = "secret"
    password_hash = hasher.hash_password(password)

    # Act
    result = hasher.verify_password(password, password_hash)

    # Assert
    assert result is True


def test_verify_password_rejects_wrong_password() -> None:
    # Arrange
    hasher = PBKDF2PasswordHasher()
    password_hash = hasher.hash_password("secret")

    # Act
    result = hasher.verify_password("wrong", password_hash)

    # Assert
    assert result is False


def test_verify_password_rejects_wrong_algo() -> None:
    # Arrange
    hasher = PBKDF2PasswordHasher()
    password_hash = "wrong$1$abc$def"

    # Act
    result = hasher.verify_password("secret", password_hash)

    # Assert
    assert result is False
