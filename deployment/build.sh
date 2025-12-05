#/bin/bash

echo "Poetry lock checks"

echo "Root check"
poetry lock
poetry install
echo ""

echo "Logslib check"
cd common/logs
poetry lock
poetry install
cd -
echo ""

echo "Rmqlib check"
cd common/rmqlib
poetry lock
poetry install
cd -
echo ""

echo "S3lib check"
cd common/s3lib
poetry lock
poetry install
cd -
echo ""

echo "PGlib check"
cd common/pglib
poetry lock
poetry install
cd -
echo ""

echo "Build worker.."
docker build -f worker/Dockerfile -t convertinio/worker:latest .
echo "\n\nBuild manager.."
docker build -f manager/Dockerfile -t convertinio/manager:latest .
