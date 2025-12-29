# TG BOT

## Project Structure

```txt
src/
  manager/
    domain/
    application/
    infrastructure/
    presentation/
tests/
  unit/
  integration/
```

Rules:

- Dependencies flow inward: presentation → application → domain
- `domain` contains only business logic, no external dependencies
- `infrastructure` implements interfaces defined in `application`

---

## Architecture Principles (if applicable)

- Follow Clean Architecture by default
- Depend on abstractions, not concrete implementations
- Extend behavior via composition, not modification
- Keep modules small with a single responsibility

---

## Tooling & Standards (Mandatory)

- Python **3.12**
- Task runner: `make`
- Formatting & linting: **Ruff**
- Type checking: **mypy**
- Testing: **pytest** with coverage
- All code must be **fully type annotated**

Common commands:

```sh
make lint
make test
make run
```

---

## Testing Rules (Mandatory)

- Tests mirror `src/` structure
- Use `unit/`, `integration/`
- Use **Arrange / Act / Assert** with explicit comments
- Do not add comments in tests except parametrization case descriptions
- Name tests by behavior and expected outcome
- Prefer unit tests; add integration tests when behavior spans layers
- Keep tests deterministic, fast, and isolated from network/IO

## Additional

- Not use `datetime.utcnow()` that deprecated. Use this variant:

  ```python
  from datetime import UTC, datetime
  datetime.now(UTC)
  ```
