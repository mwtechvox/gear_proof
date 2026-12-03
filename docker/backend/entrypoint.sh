#!/usr/bin/env sh
set -eu

mkdir -p /app/backend/staticfiles /app/backend/media
chown -R app:app /app/backend/staticfiles /app/backend/media
gosu app python manage.py migrate --noinput
gosu app python manage.py collectstatic --noinput
exec gosu app "$@"
