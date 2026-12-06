#!/usr/bin/env bash
# Comandos de construcción para Render. Se detiene ante el primer error.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
python manage.py crear_grupos
