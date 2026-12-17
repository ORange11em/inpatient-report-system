#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
BUNDLE_PATH="${REPO_ROOT}/../inpatient-docker-bundle.tar"

echo "[1/3] Building inpatient-web:latest (linux/amd64)..."
docker build --platform linux/amd64 -t inpatient-web:latest "${REPO_ROOT}"

echo "[2/3] Pulling postgres:17-alpine (linux/amd64)..."
docker pull --platform linux/amd64 postgres:17-alpine

echo "[3/3] Exporting combined Docker bundle to ${BUNDLE_PATH}..."
docker save -o "${BUNDLE_PATH}" inpatient-web:latest postgres:17-alpine

echo "Done! Offline Docker bundle saved to: ${BUNDLE_PATH}"
