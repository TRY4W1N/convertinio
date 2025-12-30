# Contributing to Convertinio

## Branches

Формат: `prefix/location/description`

Префиксы:

- `feature/` - добавление нового функционала.
- `bugfix/` - исправление багов.
- `docs/` - обновление документации.

Локации:

- `worker/` - изменения в worker'e.
- `manager/` - изменения в manager'e.
- `libs/*name*/` - изменение в libs библиотеке.
- `deployment/` - изменения в ci/deployment.
- `project/` - тут подходит работа связанная с целым проектом, к примеру, добавление линтеров, Makefile's и т.д.

Примеры:

- `feature/worker/processing-service-implement-v2` - добавление имплементации сервиса процессинга в worker'e.
- `feature/libs/aboba/create-aboba-lib` - добавление в libs новой библиотеки aboba.
- `docs/project/update-arch-schema` - обновление архитектурной схемы проекта.

## Database migration

[Используем готовый бинарь для мануальных миграций](https://github.com/amacneil/dbmate)

Установить/Обновить:

```sh
curl -fsSL -o deployment/dbmate https://github.com/amacneil/dbmate/releases/latest/download/dbmate-linux-amd64
chmod +x deployment/dbmate
./deployment/dbmate --help
```

### Migration cmd

Базы которые необходимо создать вручную:

- `convertinio_manager`
- `convertinio_worker`

`-u "postgres://username:password@127.0.0.1:5432/database_name?sslmode=disable"`

При создании миграции для сервиса, указываем его личную папку миграций:

```sh
# Создали папку
mkdir -p *service*/data/postgres

# Создали новую миграцию..
./deployment/dbmate \
    -u "postgres://*username*:*password*@127.0.0.1:5432/*database_name*?sslmode=disable" \
    -d "*service*/data/postgres" new *name of migration*
```

Пример:

```sh
# Создаём новую миграцию с временной меткой и названием по пути manager/data/postgres
./deployment/dbmate \
    -u "postgres://postgres:postgres@127.0.0.1:5432/convertinio_manager?sslmode=disable" \
    -d "manager/data/postgres" new create_task_table

# Редактируем полученный файл, вставляем UP, DOWN stmt

# Применяем миграцию
./deployment/dbmate \
    -u "postgres://postgres:postgres@127.0.0.1:5432/convertinio_manager?sslmode=disable" \
    -d "manager/data/postgres" up

# Проверяем выполнение миграции..
```

## Debug image

```bash
# К примеру хотим дебажить `worker`
# В первом терминале
docker run --name convertinio-debug-container -it convertinio/worker /bin/sh -c "while true; do sleep 60; done" --rm
# Во втором терминале
docker exec -it convertinio-debug-container /bin/bash
# Выполняем команды внутри контейнера.. смотрим файлы и т.д..
```
