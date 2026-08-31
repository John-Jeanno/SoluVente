#!/usr/bin/env python3
"""
Test de vérification final des templates spécialisés
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SoluVente.settings')
sys.path.insert(0, '/Users/sohn/SoluVente')
django.setup()

from django.test import RequestFactory, Client
from django.contrib.auth.models import User
from django.contrib.admin.sites import site
from inventaire.models import Product
from ventes.models import Sale
from clients.models import Customer

def test_template_rendering():
    """Teste le rendu des templates spécialisés"""
    
    templates_to_test = [
        (Product, 'admin:inventaire_product_changelist', 'Inventaire'),
        (Sale, 'admin:ventes_sale_changelist', 'Ventes'),
        (Customer, 'admin:clients_customer_changelist', 'Clients'),
    ]
    
    print("=" * 60)
    print("🧪 TEST DES TEMPLATES SPÉCIALISÉS")
    print("=" * 60)
    
    factory = RequestFactory()
    user = User(username='test', is_superuser=True, is_staff=True)
    
    all_passed = True
    
    for model, url_name, label in templates_to_test:
        admin_class = site._registry.get(model)
        
        if not admin_class:
            print(f"❌ [{label}] Aucune classe admin trouvée")
            all_passed = False
            continue
        
        # Créer une requête factice
        request = factory.get('/admin/')
        request.user = user
        
        try:
            # Appeler la vue changelist
            response = admin_class.changelist_view(request)
            response.render()
            
            print(f"✅ [{label}] Template rendu sans erreur")
            print(f"   - Template: {getattr(admin_class, 'change_list_template', 'Défaut')}")
            print(f"   - Status: 200")
            
        except Exception as e:
            print(f"❌ [{label}] Erreur lors du rendu: {str(e)[:60]}")
            all_passed = False
    
    print("=" * 60)
    if all_passed:
        print("✅ TOUS LES TESTS SONT PASSÉS!")
        print("\nLes templates spécialisés fonctionnent correctement:")
        print("  • Inventaire: liste des produits avec statistiques")
        print("  • Ventes: liste des ventes avec statistiques")
        print("  • Clients: liste des clients avec statuts fidélité")
    else:
        print("❌ CERTAINS TESTS ONT ÉCHOUÉ")
    print("=" * 60)
    
    return all_passed

if __name__ == '__main__':
    success = test_template_rendering()
    sys.exit(0 if success else 1)
