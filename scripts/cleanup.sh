#!/usr/bin/env bash
set -euo pipefail

docker compose -f docker-compose.yaml down --rmi all -v --remove-orphans
