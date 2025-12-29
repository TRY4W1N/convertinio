from manager.infrastructure.repository.utils import is_pg_err


def test_is_pg_err_matches_sqlstate() -> None:
    # Arrange
    class DummyError(Exception):
        pass

    dummy = DummyError("inner")
    setattr(dummy, "sqlstate", "23505")  # noqa: B010

    # Act
    try:
        raise Exception("outer") from dummy
    except Exception as exc:
        result = is_pg_err(exc, "23505")

    # Assert
    assert result is True


def test_is_pg_err_matches_type() -> None:
    # Arrange
    class DummyError(Exception):
        pass

    dummy = DummyError("inner")

    # Act
    try:
        raise Exception("outer") from dummy
    except Exception as exc:
        result = is_pg_err(exc, DummyError)

    # Assert
    assert result is True


def test_is_pg_err_no_match() -> None:
    # Arrange
    class DummyError(Exception):
        pass

    dummy = DummyError("inner")
    setattr(dummy, "sqlstate", "23505")  # noqa: B010

    # Act
    try:
        raise Exception("outer") from dummy
    except Exception as exc:
        result = is_pg_err(exc, "99999")

    # Assert
    assert result is False
