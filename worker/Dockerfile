ARG DST=/src
ARG SERVICE_NAME=worker
ARG DST_APP=${DST}/app

FROM python:3.12-slim AS build_stage

ARG DST
ARG DST_APP
ARG SERVICE_NAME
ENV POETRY_VIRTUALENVS_CREATE=true \
    POETRY_VIRTUALENVS_IN_PROJECT=true \
    PIP_DISABLE_PIP_VERSION_CHECK=on \
    POETRY_VERSION=1.8.2

WORKDIR ${DST}

RUN pip3 install "poetry==$POETRY_VERSION" --no-cache-dir
COPY ./libs/ ${DST}/libs/
COPY ./common/ ${DST}/common/

WORKDIR ${DST_APP}

COPY ./${SERVICE_NAME}/poetry.lock ./${SERVICE_NAME}/pyproject.toml ./
RUN poetry install --only main --no-interaction


FROM python:3.12-slim AS ffmpeg_base

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg libmagic1 \
    && rm -rf /var/lib/apt/lists/*


FROM ffmpeg_base AS runtime_stage

ARG DST_APP
ARG SERVICE_NAME
ENV VIRTUAL_ENV=$DST_APP/.venv \
    PATH="$DST_APP/.venv/bin:$PATH"

COPY --from=build_stage ${VIRTUAL_ENV} ${VIRTUAL_ENV}

WORKDIR ${DST_APP}

COPY ./${SERVICE_NAME}/src ./
CMD ["python3", "-m", "worker.main"]
