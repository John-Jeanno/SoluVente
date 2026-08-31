#!/usr/bin/env python3
"""Debug script to check what context variables are available in the admin change_form"""

import django
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SoluVente.settings')
django.setup()

from django.test import Client
from django.contrib.auth.models import User

# Create a test user
user, _ = User.objects.get_or_create(username='testadmin', is_staff=True, is_superuser=True)

# Create client and login
client = Client()
client.force_login(user)

# Get the add form page
response = client.get('/admin/vendeurs/vendeur/add/')

print("Response status:", response.status_code)
print("\nContext keys available:")
if hasattr(response, 'context'):
    for key in response.context.keys():
        print(f"  - {key}")
        
    # Check specific keys
    if 'adminform' in response.context:
        print("\n✅ adminform is available")
        adminform = response.context['adminform']
        print(f"  Type: {type(adminform)}")
        print(f"  Content: {adminform}")
    else:
        print("\n❌ adminform is NOT available")
        
    if 'form' in response.context:
        print("\n✅ form is available")
        form = response.context['form']
        print(f"  Fields: {list(form.fields.keys())}")
    else:
        print("\n❌ form is NOT available")
