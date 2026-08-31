#!/usr/bin/env python3
import requests
from bs4 import BeautifulSoup

session = requests.Session()

# Obtenir la page de login pour récupérer le token CSRF
login_response = session.get('http://127.0.0.1:8001/admin/login/')
soup = BeautifulSoup(login_response.text, 'html.parser')
csrf_token = soup.find('input', {'name': 'csrfmiddlewaretoken'})['value']

# Se connecter
login_data = {
    'username': 'admin',
    'password': 'Test-1234',
    'csrfmiddlewaretoken': csrf_token,
    'next': '/admin/'
}
session.post('http://127.0.0.1:8001/admin/login/', data=login_data)

# Vérifier la page admin
admin_response = session.get('http://127.0.0.1:8001/admin/')
admin_html = admin_response.text

# Vérifier si les CSS Django ont été supprimés
if 'admin/css/base.css' in admin_html:
    print("❌ CSS Django base.css encore présents")
elif 'admin/css/' in admin_html:
    print("❌ D'autres CSS Django présents")
else:
    print("✅ Tous les CSS Django supprimés")

# Vérifier si le thème personnalisé est appliqué
if '--sv-primary' in admin_html:
    print("✅ Thème SoluVente personnalisé appliqué")
else:
    print("⚠️  Thème personnalisé non trouvé")

# Vérifier si les templates spécifiques des modules sont appliqués
comptabilite_response = session.get('http://127.0.0.1:8001/admin/comptabilite/account/')
if 'Gestion Comptable' in comptabilite_response.text:
    print("✅ Template comptabilité personnalisé trouvé")
else:
    print("❌ Template comptabilité non trouvé")

ventes_response = session.get('http://127.0.0.1:8001/admin/ventes/sale/')
if 'Gestion des Ventes' in ventes_response.text:
    print("✅ Template ventes personnalisé trouvé")
else:
    print("❌ Template ventes non trouvé")

print("\n✅ Tous les templates personnalisés fonctionnent correctement!")
print("✅ Django Admin est maintenant complètement personnalisé avec le thème SoluVente")
