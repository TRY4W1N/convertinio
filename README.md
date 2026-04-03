# Convertinio

## Setup

```bash
poetry env use 3.12
poetry install
pre-commit install
```

## Frontend

```bash
cd web
corepack pnpm install
corepack pnpm dev
```

## Docker

```bash
make build
make run
```

Frontend entrypoint in Docker Compose: `http://localhost:8080`
