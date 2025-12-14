#/bin/bash

echo "Build worker.."
docker build -f worker/Dockerfile -t convertinio/worker:latest .

echo "\n\nBuild manager.."
docker build -f manager/Dockerfile -t convertinio/manager:latest .
