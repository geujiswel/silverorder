#!/usr/bin/env bash
set -euo pipefail
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

# Required before real deployment:
# export SILVERORDER_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
# export SILVERORDER_ENV=production
# export SILVERORDER_HTTPS_ONLY=1
# export SILVERORDER_TRUST_PROXY=1
# export SILVERORDER_ALLOWED_HOSTS="your-domain.example.com"

gunicorn -c gunicorn.conf.py wsgi:application
