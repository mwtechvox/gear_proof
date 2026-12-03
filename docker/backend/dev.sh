#!/usr/bin/env sh
set -eu

if [ ! -x .venv/bin/python ]; then
    python -m venv .venv
fi
.venv/bin/pip install --disable-pip-version-check -r requirements.txt
.venv/bin/python manage.py migrate --noinput
exec .venv/bin/python manage.py runserver 0.0.0.0:8000
