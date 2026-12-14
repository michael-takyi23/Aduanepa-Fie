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

# Create the admin account once, from the DJANGO_SUPERUSER_* environment variables
if [ -n "$DJANGO_SUPERUSER_USERNAME" ]; then
    python manage.py createsuperuser --no-input || echo "Admin account already exists, skipping."
fi
