#!/bin/sh
set -e

mkdir -p /app/data /app/staticfiles /app/media

python manage.py migrate --noinput
python manage.py collectstatic --noinput

exec "$@"
