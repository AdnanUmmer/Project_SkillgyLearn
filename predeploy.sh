#!/usr/bin/env bash
# Render pre-deploy step: runs against the production database before each release.
set -o errexit
python manage.py migrate --no-input
python manage.py createcachetable
python manage.py ensure_admin
python manage.py seed_courses   # only loads samples into an empty database
