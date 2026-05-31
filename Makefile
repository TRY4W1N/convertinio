.PHONY: build run stop sync-deps manager-migrate-up lint clean size docker-clean

build:
	python ./config/generate.py
	./scripts/build.sh

run:
	docker compose -f docker-compose.yaml stop
	docker compose -f docker-compose.yaml up -d

stop:
	docker compose -f docker-compose.yaml stop

sync-deps:
	./scripts/sync_deps.sh

docker-clean:
	./scripts/cleanup.sh

manager-migrate-up:
	./scripts/dbmate \
    -u "postgres://postgres:postgres@127.0.0.1:5432/convertinio_manager?sslmode=disable" \
    -d "manager/data/postgres" up

lint:
	pre-commit run --all-files

clean:
	find -depth -type d -name .mypy_cache -exec rm -r '{}' +
	pyclean . --debris

size:
	cloc --vcs=git .
