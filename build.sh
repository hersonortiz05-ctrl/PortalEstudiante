#!/usr/bin/env bash
# Comandos de construcción para Render. Se detiene ante el primer error.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
python manage.py crear_grupos

# Cuenta de administración inicial: solo si se definió ADMIN_USERNAME (y ADMIN_PASSWORD) en Render.
if [ -n "${ADMIN_USERNAME:-}" ]; then
    python manage.py crear_administrador
fi

# Datos ficticios para la demostración: solo si CARGAR_DATOS_DEMO=True (requiere DEMO_PASSWORD).
if [ "${CARGAR_DATOS_DEMO:-}" = "True" ]; then
    python manage.py cargar_datos_demo
fi
