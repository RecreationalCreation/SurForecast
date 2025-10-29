#!/bin/bash
# Script para inicializar o banco de dados e rodar migrations

set -e

echo "Waiting for PostgreSQL to be ready..."
while ! pg_isready -h postgres -U "$DB_USER" -d postgres; do
  sleep 1
done

echo "PostgreSQL is ready!"
echo "Running Alembic migrations..."

# Usar a DATABASE_URL fornecida pelo docker-compose (PostgreSQL)
cd /app
/opt/venv/bin/alembic upgrade head

echo "✅ Database initialized and migrations applied!"
