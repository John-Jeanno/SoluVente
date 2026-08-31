#!/usr/bin/env python
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SoluVente.settings')
django.setup()

from django.test import Client

print("=" * 80)
print("TEST DE LA VUE DASHBOARD")
print("=" * 80)

# Test 1: Vérifier que la vue est accessible
print("\n1. Test de la route '/'")
client = Client()
try:
    response = client.get('/')
    print(f"   ✓ Status code: {response.status_code}")
    
    if response.status_code == 200:
        html = response.content.decode('utf-8')
        
        # Vérifier la présence de marqueurs clés du dashboard
        markers = {
            'base.html': '<html lang="fr">',
            'CSS framework': '--primary',
            'Navbar': 'navbar',
            'Sidebar': 'sidebar',
            'Dashboard': 'Tableau de Bord',
            'Stat cards': 'stat-card',
            'Module cards': 'module-card',
        }
        
        print(f"\n2. Analyse du contenu HTML ({len(html)} caractères)")
        for name, marker in markers.items():
            if marker in html:
                print(f"   ✓ {name} trouvé")
            else:
                print(f"   ✗ {name} NOT FOUND")
        
        # Afficher un aperçu du HTML
        print("\n3. Aperçu du HTML (100 premières lignes):")
        lines = html.split('\n')[:100]
        for i, line in enumerate(lines, 1):
            if line.strip():  # Skip empty lines
                print(f"   {i:3}: {line[:120]}")
        
    else:
        print(f"   ✗ Erreur HTTP {response.status_code}")
        print(f"   Content: {response.content.decode('utf-8')[:500]}")
        
except Exception as e:
    print(f"   ✗ Exception: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 80)
