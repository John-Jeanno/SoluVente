#!/usr/bin/env python3
import django
import os
import re

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SoluVente.settings')
django.setup()

from django.test import Client
from django.contrib.auth.models import User

# Refresh admin user
admin_user = User.objects.get_or_create(username='admin')[0]
admin_user.is_staff = True
admin_user.is_superuser = True
admin_user.set_password('admin')
admin_user.save()

# Create client and login
client = Client()
login_success = client.login(username='admin', password='admin')

if login_success:
    print('✅ Authentification réussie')
    
    response = client.get('/admin/vendeurs/vendeur/add/')
    print(f'✅ Accès au formulaire (Status: {response.status_code})')
    
    html = response.content.decode('utf-8')
    
    # Find form controls
    inputs = re.findall(r'name="(\w+)"', html)
    fields = sorted(set(inputs))
    
    print('\nChamps détectés dans le formulaire:')
    for field in fields:
        if field not in ['csrfmiddlewaretoken']:
            print(f'  ✓ {field}')
    
    # Check for expected fields
    expected = ['firstname', 'lastname', 'email', 'phone', 'username', 'password_hash', 'date_embauche', 'statut', 'commission_percent']
    missing = [f for f in expected if f not in fields]
    
    if missing:
        print(f'\n⚠️ Champs manquants: {", ".join(missing)}')
    else:
        print('\n✅ Tous les champs attendus sont présents!')
        
else:
    print('❌ Authentification échouée')


