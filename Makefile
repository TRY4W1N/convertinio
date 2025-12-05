build:
	./deployment/build.sh

run:
	docker compose -f deployment/docker-compose.yaml stop
	docker compose -f deployment/docker-compose.yaml up

update:
	./deployment/poetry_update.sh

lint:
	pre-commit run --all-files

clean:
	find -depth -type d -name .mypy_cache -exec rm -r '{}' +
	pyclean . --debris

size:
	cloc --vcs=git .
