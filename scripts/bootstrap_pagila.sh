#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

DB_HOST="${DATABASE_HOST:-localhost}"
DB_PORT="${DATABASE_PORT:-5432}"
DB_NAME="${DATABASE_NAME:-pagila}"
DB_USER="${DATABASE_USER:-postgres}"
DB_PASSWORD="${DATABASE_PASSWORD:-postgres}"

PAGILA_DIR="${PAGILA_DIR:-$ROOT_DIR/.cache/pagila}"
PAGILA_SCHEMA_SQL="$PAGILA_DIR/pagila-schema.sql"
PAGILA_DATA_SQL="$PAGILA_DIR/pagila-data.sql"

export PGPASSWORD="$DB_PASSWORD"
export DATABASE_URL="postgresql+psycopg://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}"

function require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

require_cmd psql
require_cmd curl
require_cmd unzip

if command -v docker >/dev/null 2>&1; then
  docker compose up -d postgres
fi

echo "Waiting for PostgreSQL at ${DB_HOST}:${DB_PORT}..."
until psql "postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/postgres" -c "select 1" >/dev/null 2>&1; do
  sleep 2
done

mkdir -p "$PAGILA_DIR"
if [[ ! -f "$PAGILA_SCHEMA_SQL" || ! -f "$PAGILA_DATA_SQL" ]]; then
  TMP_ZIP="$(mktemp /tmp/pagila.XXXXXX.zip)"
  echo "Downloading Pagila sample database..."
  curl -L https://github.com/devrimgunduz/pagila/archive/refs/heads/master.zip -o "$TMP_ZIP"
  unzip -o "$TMP_ZIP" -d "$ROOT_DIR/.cache" >/dev/null
  cp "$ROOT_DIR/.cache/pagila-master/pagila-schema.sql" "$PAGILA_SCHEMA_SQL"
  cp "$ROOT_DIR/.cache/pagila-master/pagila-data.sql" "$PAGILA_DATA_SQL"
fi

echo "Recreating database ${DB_NAME}..."
psql "postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/postgres" -v ON_ERROR_STOP=1 \
  -c "DROP DATABASE IF EXISTS ${DB_NAME};"
psql "postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/postgres" -v ON_ERROR_STOP=1 \
  -c "CREATE DATABASE ${DB_NAME};"

echo "Restoring Pagila schema..."
psql "postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}" -v ON_ERROR_STOP=1 \
  -f "$PAGILA_SCHEMA_SQL"

echo "Restoring Pagila data..."
psql "postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}" -v ON_ERROR_STOP=1 \
  -f "$PAGILA_DATA_SQL"

echo "Running Alembic migrations..."
"$ROOT_DIR/.venv/bin/alembic" upgrade head

echo "Applying local data patch..."
psql "postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}" -v ON_ERROR_STOP=1 \
  -f "$ROOT_DIR/scripts/restore_pagila.sql"

echo "Pagila bootstrap complete."
