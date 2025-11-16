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
- `common/*name*/` - изменение в common библиотеке.
- `deployment/` - изменения в ci/deployment.
- `project/` - тут подходит работа связанная с целым проектом, к примеру, добавление линтеров, Makefile's и т.д.

Примеры:

- `feature/worker/processing-service-implement-v2` - добавление имплементации сервиса процессинга в worker'e.
- `feature/common/aboba/create-aboba-lib` - добавление в common новой библиотеки aboba.
- `docs/project/update-arch-schema` - обновление архитектурной схемы проекта.
