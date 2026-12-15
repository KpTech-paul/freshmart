#!/bin/sh
set -e
# Optional second database used only by integration tests.
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -c "SELECT 'Create freshmart_test separately if you want to run PostgreSQL integration tests.';"
