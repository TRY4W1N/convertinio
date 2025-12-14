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

echo "Manager check"
cd manager
poetry lock
poetry install
cd -
echo ""

echo "Worker check"
cd worker
poetry lock
poetry install
cd -
echo ""
