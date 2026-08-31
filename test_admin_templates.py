#!/usr/bin/env python
import os
import sys
import django
from django.conf import settings
from django.test import RequestFactory
from django.contrib.auth.models import User
from django.contrib.admin.sites import site

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SoluVente.settings')
django.setup()

def test_admin_templates():
    # Créer une requête factice
    factory = RequestFactory()

    # Obtenir la classe admin pour Sale
    from ventes.models import Sale
    admin_class = site._registry.get(Sale)

    if not admin_class:
        print("❌ Aucune classe admin trouvée pour Sale")
        return

    print(f"✅ Classe admin trouvée: {admin_class.__class__.__name__}")
    print(f"📄 change_list_template: {getattr(admin_class, 'change_list_template', 'Non défini')}")

    # Créer un utilisateur admin factice
    user = User(username='test', is_superuser=True, is_staff=True)

    # Créer une requête pour la liste
    request = factory.get('/admin/ventes/sale/')
    request.user = user

    # Tester la vue changelist
    try:
        changelist_view = admin_class.changelist_view
        response = changelist_view(request)
        content = response.content.decode('utf-8')

        if 'TEMPLATE SPECIALISE CHARGE' in content:
            print("✅ Template spécialisé chargé avec succès!")
            print("📊 Contenu trouvé dans la réponse:")
            # Extraire et afficher les lignes pertinentes
            lines = content.split('\n')
            for i, line in enumerate(lines):
                if 'TEMPLATE SPECIALISE CHARGE' in line:
                    for j in range(max(0, i-2), min(len(lines), i+3)):
                        print(f"  {j+1}: {lines[j]}")
                    break
        else:
            print("❌ Template spécialisé NON trouvé dans la réponse")
            print("🔍 Recherche de 'Gestion des Ventes'...")
            if 'Gestion des Ventes' in content:
                print("✅ 'Gestion des Ventes' trouvé - template générique utilisé")
            else:
                print("❌ Même 'Gestion des Ventes' non trouvé")

    except Exception as e:
        print(f"❌ Erreur lors du test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_admin_templates()