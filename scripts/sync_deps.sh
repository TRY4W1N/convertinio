#/bin/bash

echo "Poetry lock checks"

echo "Root check"
poetry lock
poetry install
echo ""

echo "Logslib check"
cd libs/logs
poetry lock
poetry install
cd -
echo ""

echo "Rmqlib check"
cd libs/rmqlib
poetry lock
poetry install
cd -
echo ""

echo "S3lib check"
cd libs/s3lib
poetry lock
poetry install
cd -
echo ""

echo "PGlib check"
cd libs/pglib
poetry lock
poetry install
cd -
echo ""

echo "Common check"
cd common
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

echo "Tgbot check"
cd tgbot
poetry lock
poetry install
cd -
echo ""
