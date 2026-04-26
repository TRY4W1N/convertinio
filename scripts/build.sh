#/bin/bash

echo "Build worker.."
docker build -f worker/Dockerfile -t convertinio/worker:latest .

echo "\n\nBuild web.."
docker build -f web/Dockerfile -t convertinio/web:latest .

echo "\n\nBuild manager.."
docker build -f manager/Dockerfile -t convertinio/manager:latest .

echo "\n\nBuild manager-migrate.."
docker build -f manager/Dockerfile.migrate -t convertinio/manager-migrate:latest .

# echo "\n\nBuild tgbot.."
# docker build -f tgbot/Dockerfile -t convertinio/tgbot:latest .
