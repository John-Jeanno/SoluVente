#!/usr/bin/env python
"""
Script pour générer des données d'exemple dans tous les modèles SoluVente.
Utilisation: python manage.py shell < seed_data.py
"""

import os
import django
from django.utils import timezone
from datetime import datetime, timedelta
import random

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SoluVente.settings')
django.setup()

from django.contrib.auth.models import User
from inventaire.models import Entrepot, Rayon, Category, Product, Lot, Stock, MouvementStock
from ventes.models import Sale, SaleItem, Payment, Invoice, CreditNote
from clients.models import Customer, Coupon, LoyaltyCard, TierDiscount, Newsletter
from comptabilite.models import Account, Journal, Entry, BankAccount, BankTransaction, TaxRate, TaxDeclaration
from tresorerie.models import CashFlow, BankReconciliation, TreasuryForecast
from codes.models import BarcodeEAN13, BarcodeLabel
from achats.models import Supplier, PurchaseOrder, Reception, SupplierInvoice, ReorderRule
from vendeurs.models import Vendeur, CaisseSession, VentesVendeur

print("🌱 Début de la création des données d'exemple...\n")

# ==================== VENDEURS ====================
print("👤 Création des vendeurs...")
vendeurs_data = [
    {'firstname': 'Mamadou', 'lastname': 'Diallo', 'email': 'mamadou@example.com', 'username': 'mamadou', 'commission_percent': 5.0},
    {'firstname': 'Awa', 'lastname': 'Ba', 'email': 'awa@example.com', 'username': 'awa', 'commission_percent': 5.5},
    {'firstname': 'Serigne', 'lastname': 'Fall', 'email': 'serigne@example.com', 'username': 'serigne', 'commission_percent': 4.8},
]

vendeurs = []
for data in vendeurs_data:
    user, _ = User.objects.get_or_create(
        username=data['username'],
        defaults={'email': data['email'], 'first_name': data['firstname'], 'last_name': data['lastname']}
    )
    vendeur, created = Vendeur.objects.get_or_create(
        email=data['email'],
        defaults={
            'firstname': data['firstname'],
            'lastname': data['lastname'],
            'username': data['username'],
            'commission_percent': data['commission_percent'],
            'user': user,
            'statut': 'actif',
            'date_embauche': timezone.now().date()
        }
    )
    if created:
        print(f"  ✓ Vendeur: {vendeur.full_name}")
    vendeurs.append(vendeur)

# ==================== INVENTAIRE ====================
print("\n📦 Création des entrepôts et rayons...")
entrepots = []
for i in range(2):
    entrepot, created = Entrepot.objects.get_or_create(
        nom=f"Entrepôt {i+1}",
        defaults={'lieu': f"Zone {i+1}, Dakar"}
    )
    if created:
        print(f"  ✓ Entrepôt: {entrepot.nom}")
    entrepots.append(entrepot)

rayons = []
rayon_noms = ["Fruits & Légumes", "Produits Laitiers", "Viandes", "Épices", "Boissons", "Produits Secs"]
for nom in rayon_noms:
    rayon, created = Rayon.objects.get_or_create(
        nom=nom,
        entrepot=entrepots[0] if entrepots else None
    )
    if created:
        print(f"  ✓ Rayon: {rayon.nom}")
    rayons.append(rayon)

print("\n🏷️  Création des catégories...")
categories = []
cat_noms = ["Alimentaire", "Électronique", "Textile", "Hygiène", "Maison"]
for nom in cat_noms:
    cat, created = Category.objects.get_or_create(nom=nom)
    if created:
        print(f"  ✓ Catégorie: {cat.nom}")
    categories.append(cat)

print("\n📊 Création des produits...")
products = []
products_data = [
    {'nom': 'Riz blanc (5kg)', 'prix': 8500, 'cat': 0, 'rayon': 0},
    {'nom': 'Huile de cuisine (1L)', 'prix': 2800, 'cat': 0, 'rayon': 0},
    {'nom': 'Lait frais', 'prix': 1500, 'cat': 0, 'rayon': 1},
    {'nom': 'Pain complet', 'prix': 500, 'cat': 0, 'rayon': 0},
    {'nom': 'Viande de bœuf (kg)', 'prix': 3500, 'cat': 0, 'rayon': 2},
    {'nom': 'Sucre blanc (kg)', 'prix': 1200, 'cat': 0, 'rayon': 4},
    {'nom': 'Café moulu', 'prix': 3500, 'cat': 0, 'rayon': 4},
    {'nom': 'Thé premium', 'prix': 2000, 'cat': 0, 'rayon': 4},
    {'nom': 'Savon de toilette', 'prix': 800, 'cat': 3, 'rayon': 5},
    {'nom': 'Dentifrice menthe', 'prix': 1000, 'cat': 3, 'rayon': 5},
]

for data in products_data:
    prod, created = Product.objects.get_or_create(
        nom=data['nom'],
        defaults={
            'prix_achat': data['prix'] * 0.6,
            'prix_vente': data['prix'],
            'category': categories[data['cat']] if categories else None,
            'rayon': rayons[data['rayon']] if rayons else None,
        }
    )
    if created:
        print(f"  ✓ Produit: {prod.nom}")
    products.append(prod)

# ==================== FOURNISSEURS ====================
print("\n🏪 Création des fournisseurs...")
suppliers = []
suppliers_data = [
    {'nom': 'Fournisseur Sénégal SA', 'email': 'contact@fournisseur-senegal.sn', 'ville': 'Dakar'},
    {'nom': 'Agro Exports Ltd', 'email': 'info@agroexports.sn', 'ville': 'Kaolack'},
    {'nom': 'Distribution Centrale', 'email': 'sales@distcentrale.sn', 'ville': 'Thiès'},
]

for data in suppliers_data:
    supplier, created = Supplier.objects.get_or_create(
        nom=data['nom'],
        defaults={'email': data['email'], 'ville': data['ville']}
    )
    if created:
        print(f"  ✓ Fournisseur: {supplier.nom}")
    suppliers.append(supplier)

# ==================== CLIENTS ====================
print("\n👥 Création des clients...")
customers = []
customer_noms = [
    ('Fatou', 'Sow'), ('Assane', 'Diouf'), ('Aïssatou', 'Ndiaye'),
    ('Cheikh', 'Sane'), ('Miriam', 'Leye')
]

for prenom, nom in customer_noms:
    customer, created = Customer.objects.get_or_create(
        nom=nom,
        defaults={
            'prenom': prenom,
            'email': f'{prenom.lower()}@example.com',
            'telephone': f'+22177{random.randint(1000000, 9999999)}',
            'ville': 'Dakar'
        }
    )
    if created:
        print(f"  ✓ Client: {customer.nom}, {customer.prenom}")
    customers.append(customer)

# ==================== VENTES ====================
print("\n🛒 Création des ventes...")
sales = []
for i in range(8):
    sale, created = Sale.objects.get_or_create(
        defaults={
            'customer': customers[i % len(customers)] if customers else None,
            'vendeur': vendeurs[i % len(vendeurs)] if vendeurs else None,
            'montant_total': random.randint(5000, 50000),
            'date': timezone.now() - timedelta(days=random.randint(0, 30)),
            'statut': 'complète' if random.random() > 0.2 else 'en_cours'
        }
    )
    if created:
        print(f"  ✓ Vente #{sale.id} - {sale.montant_total} FCFA")
        
        # Ajouter des articles à la vente
        if products:
            for _ in range(random.randint(1, 3)):
                product = random.choice(products)
                quantity = random.randint(1, 5)
                SaleItem.objects.get_or_create(
                    sale=sale,
                    product=product,
                    defaults={
                        'quantity': quantity,
                        'prix_unitaire': product.prix_vente,
                        'prix_total': product.prix_vente * quantity
                    }
                )
    sales.append(sale)

# ==================== PAIEMENTS ====================
print("\n💳 Création des paiements...")
for sale in sales[:5]:
    payment, created = Payment.objects.get_or_create(
        sale=sale,
        defaults={
            'montant': sale.montant_total,
            'moyen': random.choice(['espece', 'cheque', 'virement']),
            'date': sale.date,
            'statut': 'confirme'
        }
    )
    if created:
        print(f"  ✓ Paiement sale #{sale.id}")

# ==================== CODES-BARRES ====================
print("\n🏷️  Création des codes-barres...")
for i, product in enumerate(products[:5]):
    barcode, created = BarcodeEAN13.objects.get_or_create(
        product=product,
        defaults={'ean13_code': f'{221000000000 + i}'}
    )
    if created:
        print(f"  ✓ Code-barres pour {product.nom}")

# ==================== COUPON ====================
print("\n🎟️  Création des coupons...")
coupons_data = [
    {'code': 'PROMO2025', 'reduction': 10},
    {'code': 'NOEL2024', 'reduction': 15},
    {'code': 'EASTER', 'reduction': 20},
]

for data in coupons_data:
    coupon, created = Coupon.objects.get_or_create(
        code=data['code'],
        defaults={
            'reduction': data['reduction'],
            'date_debut': timezone.now(),
            'date_fin': timezone.now() + timedelta(days=30),
            'statut': 'actif'
        }
    )
    if created:
        print(f"  ✓ Coupon: {coupon.code} ({coupon.reduction}%)")

# ==================== COMPTABILITÉ ====================
print("\n📚 Création des comptes comptables...")
accounts = []
account_noms = ['Caisse', 'Banque', 'Ventes', 'Achats', 'Charges', 'Immobilisations']
for nom in account_noms:
    account, created = Account.objects.get_or_create(
        numero=f"{1000 + len(accounts)}",
        defaults={'intitule': nom}
    )
    if created:
        print(f"  ✓ Compte: {account.intitule}")
    accounts.append(account)

print("\n📖 Création du journal...")
journal, created = Journal.objects.get_or_create(
    code='VTE',
    defaults={'intitule': 'Journal des Ventes'}
)
if created:
    print(f"  ✓ Journal: {journal.intitule}")

# ==================== TRÉSORERIE ====================
print("\n💰 Création des mouvements de trésorerie...")
for i in range(5):
    cashflow, created = CashFlow.objects.get_or_create(
        defaults={
            'nature': random.choice(['entree', 'sortie']),
            'montant': random.randint(5000, 100000),
            'description': f'Mouvement #{i+1}',
            'date': timezone.now() - timedelta(days=random.randint(0, 30))
        }
    )
    if created:
        print(f"  ✓ Mouvement de trésorerie: {cashflow.montant} FCFA")

# ==================== CAISSE ====================
print("\n🏪 Création des sessions de caisse...")
for vendeur in vendeurs[:3]:
    caisse, created = CaisseSession.objects.get_or_create(
        vendeur=vendeur,
        statut='ouvert',
        defaults={
            'montant_ouverture': random.randint(10000, 50000),
            'notes_ouverture': 'Session d\'ouverture'
        }
    )
    if created:
        print(f"  ✓ Session caisse pour {vendeur.full_name}")

print("\n✅ Création des données d'exemple terminée!")
print(f"\n📊 Résumé:")
print(f"  - Vendeurs: {Vendeur.objects.count()}")
print(f"  - Produits: {Product.objects.count()}")
print(f"  - Clients: {Customer.objects.count()}")
print(f"  - Ventes: {Sale.objects.count()}")
print(f"  - Fournisseurs: {Supplier.objects.count()}")
print(f"  - Comptes: {Account.objects.count()}")
print(f"  - Sessions caisse: {CaisseSession.objects.count()}")
