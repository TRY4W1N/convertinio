#/bin/bash

echo "Build worker.."
docker build -f worker/Dockerfile -t convertinio/worker:latest .
echo "\n\nBuild gateway.."
docker build -f gateway/Dockerfile -t convertinio/gateway:latest .
