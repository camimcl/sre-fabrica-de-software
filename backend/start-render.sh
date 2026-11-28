#!/bin/sh
set -e
alembic upgrade head
# Cria a conta QA inicial no primeiro deploy (a senha é gerada pelo Render e fica nas variáveis de ambiente).
if [ -n "${LOADFORGE_BOOTSTRAP_QA_EMAIL:-}" ] && [ -n "${LOADFORGE_BOOTSTRAP_QA_PASSWORD:-}" ]; then
  printf '%s\n%s\n' "$LOADFORGE_BOOTSTRAP_QA_PASSWORD" "$LOADFORGE_BOOTSTRAP_QA_PASSWORD" | \
    python -m app.cli create-qa --name "QA Grupo 21" --email "$LOADFORGE_BOOTSTRAP_QA_EMAIL" || echo "conta QA inicial já existe ou não pôde ser criada"
fi
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-10000}"
