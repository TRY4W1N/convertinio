build:
	./deployment/build.sh

run:
	docker compose -f deployment/docker-compose.yaml stop
	docker compose -f deployment/docker-compose.yaml up
