#!/usr/bin/env python3
"""
Script to reset admin superuser password to Test-1234
Usage: python3 reset_admin_password.py
"""

import os
import sys
import django

# Add the project directory to the Python path
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SoluVente.settings')

django.setup()

from django.contrib.auth import get_user_model

def reset_admin_password():
    User = get_user_model()

    try:
        admin_user = User.objects.get(username='admin')
        admin_user.set_password('Test-1234')
        admin_user.save()
        print('✅ Superuser "admin" password reset to "Test-1234"')
    except User.DoesNotExist:
        print('❌ Superuser "admin" does not exist')
        return False

    return True

if __name__ == '__main__':
    reset_admin_password()