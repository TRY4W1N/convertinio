# Convertinio

## Setup

```bash
poetry env use 3.12
poetry install
pre-commit install
```

## Docker

```bash
make build
make run
```

### Debug image

```bash
# Want debug `worker`
# First terminal
docker run --name convertinio-debug-container -it convertinio/worker /bin/sh -c "while true; do sleep 60; done"
# Second terminal
docker exec -it convertinio-debug-container /bin/bash
# Do some commands .. see files and anything else you want.
```
