#!/usr/bin/env bash
# Render build script: runs on every deploy.
set -o errexit

pip install -r requirements.txt

# Gather CSS, JavaScript and images into staticfiles/ for WhiteNoise to serve
python manage.py collectstatic --no-input

# Apply any outstanding database migrations
python manage.py migrate

# Create the restaurant tables and menu (safe to run again: it updates, never duplicates)
python manage.py populate_db

# Create the admin account once, from the DJANGO_SUPERUSER_* environment variables.
# Only when both a username and a password are set, so the account is never
# created without a working password.
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
    python manage.py createsuperuser --no-input || echo "Admin account already exists, skipping."
elif [ -n "$DJANGO_SUPERUSER_USERNAME" ]; then
    echo "DJANGO_SUPERUSER_PASSWORD is not set, so the admin account was not created."
fi
