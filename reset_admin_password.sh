#!/bin/bash
# Script to reset admin password to Test-1234
# Usage: ./reset_admin_password.sh

cd "$(dirname "$0")"
source .venv/bin/activate
python3 manage.py reset_admin_password