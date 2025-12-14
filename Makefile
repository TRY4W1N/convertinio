build:
	./deployment/build.sh

run:
	docker compose -f deployment/docker-compose.yaml stop
	docker compose -f deployment/docker-compose.yaml up

sync-deps:
	./deployment/poetry_update.sh

manager-migrate-up:
	./deployment/dbmate \
    -u "postgres://postgres:postgres@127.0.0.1:5432/convertinio_manager?sslmode=disable" \
    -d "manager/data/postgres" up

lint:
	pre-commit run --all-files

clean:
	find -depth -type d -name .mypy_cache -exec rm -r '{}' +
	pyclean . --debris

size:
	cloc --vcs=git .
