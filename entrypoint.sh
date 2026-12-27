#!/bin/bash

set -e

echo "Aguardando o banco de dados..."
sleep 2

echo "Aplicando migrações..."
python manage.py migrate --noinput

echo "Coletando arquivos estáticos..."
python manage.py collectstatic --noinput

echo "Iniciando o processo principal..."
exec "$@"
