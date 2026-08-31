import os
import django
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SoluVente.settings')
sys.path.insert(0, '/Users/sohn/SoluVente')
django.setup()

from django.test import RequestFactory
from django.contrib.auth.models import User
from django.contrib.admin.sites import site
from inventaire.models import Product

# Obtenir la classe admin
admin_class = site._registry.get(Product)

if not admin_class:
    print("❌ Aucune classe admin trouvée pour Product")
    sys.exit(1)

print(f"✅ Classe admin trouvée: {admin_class.__class__.__name__}")
print(f"📄 change_list_template: {getattr(admin_class, 'change_list_template', 'Non défini')}")

# Créer une requête factice
factory = RequestFactory()
user = User(username='test', is_superuser=True, is_staff=True)
request = factory.get('/admin/inventaire/product/')
request.user = user

try:
    response = admin_class.changelist_view(request)
    response.render()
    content = response.content.decode('utf-8')
    
    if 'Gestion de l\'Inventaire' in content or 'inventaire' in content.lower():
        print("✅ Template rendu avec succès!")
        print("✅ Pas d'erreur 'Product object is not iterable'")
    else:
        print("⚠️ Template rendu mais contenu inattendu")
        
except Exception as e:
    print(f"❌ Erreur lors du rendu: {e}")
    import traceback
    traceback.print_exc()
