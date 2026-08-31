import requests
from bs4 import BeautifulSoup

# Créer une session
session = requests.Session()

# Se connecter
login_data = {
    'username': 'admin',
    'password': 'Test-1234',
    'csrfmiddlewaretoken': '',  # Sera rempli après
    'next': '/admin/'
}

# Obtenir le token CSRF
response = session.get('http://127.0.0.1:8001/admin/login/')
soup = BeautifulSoup(response.text, 'html.parser')
csrf_token = soup.find('input', {'name': 'csrfmiddlewaretoken'})['value']
login_data['csrfmiddlewaretoken'] = csrf_token

# Se connecter
response = session.post('http://127.0.0.1:8001/admin/login/', data=login_data)

# Vérifier la page admin
response = session.get('http://127.0.0.1:8001/admin/comptabilite/account/')
if 'Gestion Comptable' in response.text:
    print('✅ Template comptabilité personnalisé trouvé')
else:
    print('❌ Template comptabilité non trouvé')

response = session.get('http://127.0.0.1:8001/admin/ventes/sale/')
if 'Gestion des Ventes' in response.text:
    print('✅ Template ventes personnalisé trouvé')
else:
    print('❌ Template ventes non trouvé')

# Vérifier que les CSS Django sont supprimés
response = session.get('http://127.0.0.1:8001/admin/')
if 'admin/css/base.css' not in response.text:
    print('✅ CSS Django supprimés')
else:
    print('❌ CSS Django encore présents')