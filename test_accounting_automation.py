"""
Script de test pour le système d'automatisation comptable
Démontre comment les écritures comptables sont créées automatiquement depuis :
- Les ventes client
- Les paiements clients
- Les factures fournisseurs
- Les paiements fournisseurs
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SoluVente.settings')
django.setup()

from decimal import Decimal
from django.utils import timezone
from datetime import datetime
from ventes.models import Sale, SaleItem, Payment
from achats.models import SupplierInvoice, SupplierPayment, Supplier
from comptabilite.models import Entry, Journal, Account
from inventaire.models import Product


def test_automatic_accounting():
    """Teste la création automatique des écritures comptables"""
    
    print("\n" + "="*80)
    print("TEST AUTOMATISATION COMPTABLE - SÉNÉGAL (OHADA)")
    print("="*80 + "\n")
    
    # 1. TESTER UNE VENTE CLIENT
    print("1️⃣  TEST VENTE CLIENT")
    print("-" * 80)
    
    try:
        # Créer une vente test
        sale = Sale.objects.create(
            total=Decimal('100000.00'),
            status='OUVERTE'
        )
        print(f"✓ Vente créée : ID {sale.pk}, Montant: {sale.total} FCFA")
        
        # Vérifier les écritures créées
        entries = Entry.objects.filter(reference__startswith=f"VTE-{sale.pk:06d}")
        print(f"✓ Écritures créées: {entries.count()}")
        for entry in entries:
            print(f"  - {entry.reference}: {entry.account.code} ({entry.account.name})")
            print(f"    Débit: {entry.debit} | Crédit: {entry.credit}")
        
    except Exception as e:
        print(f"✗ Erreur: {str(e)}")
    
    print("\n")
    
    # 2. TESTER UN PAIEMENT CLIENT
    print("2️⃣  TEST PAIEMENT CLIENT")
    print("-" * 80)
    
    try:
        # Créer un paiement
        payment = Payment.objects.create(
            sale=sale,
            method='CB',
            amount=Decimal('100000.00')
        )
        print(f"✓ Paiement reçu : {payment.amount} FCFA via {payment.get_method_display()}")
        
        # Vérifier les écritures créées
        entries = Entry.objects.filter(reference__startswith=f"PY-{sale.pk:06d}")
        print(f"✓ Écritures créées: {entries.count()}")
        for entry in entries:
            print(f"  - {entry.reference}: {entry.account.code} ({entry.account.name})")
            print(f"    Débit: {entry.debit} | Crédit: {entry.credit}")
        
    except Exception as e:
        print(f"✗ Erreur: {str(e)}")
    
    print("\n")
    
    # 3. TESTER UNE FACTURE FOURNISSEUR
    print("3️⃣  TEST FACTURE FOURNISSEUR")
    print("-" * 80)
    
    try:
        # Créer un fournisseur
        supplier, _ = Supplier.objects.get_or_create(
            name="CBAO Senegal",
            defaults={'email': 'contact@cbao.sn'}
        )
        
        # Créer une facture fournisseur
        supplier_inv = SupplierInvoice.objects.create(
            supplier=supplier,
            number=f'INV-{datetime.now().strftime("%Y%m%d%H%M%S")}',
            amount_ht=Decimal('250000.00'),
            vat_rate=Decimal('18.00'),
            amount_vat=Decimal('45000.00'),
            amount_ttc=Decimal('295000.00'),
            status='pending'
        )
        print(f"✓ Facture fournisseur créée : {supplier_inv.number}")
        print(f"  Montant HT: {supplier_inv.amount_ht} FCFA")
        print(f"  TVA (18%): {supplier_inv.amount_vat} FCFA")
        print(f"  Total TTC: {supplier_inv.amount_ttc} FCFA")
        
        # Vérifier les écritures créées
        entries = Entry.objects.filter(reference__startswith=f"ACH-{supplier_inv.pk:06d}")
        print(f"✓ Écritures créées: {entries.count()}")
        for entry in entries:
            print(f"  - {entry.reference}: {entry.account.code} ({entry.account.name})")
            print(f"    Débit: {entry.debit} | Crédit: {entry.credit}")
        
    except Exception as e:
        print(f"✗ Erreur: {str(e)}")
    
    print("\n")
    
    # 4. TESTER UN PAIEMENT FOURNISSEUR
    print("4️⃣  TEST PAIEMENT FOURNISSEUR")
    print("-" * 80)
    
    try:
        # Créer un paiement fournisseur
        supplier_payment = SupplierPayment.objects.create(
            supplier_invoice=supplier_inv,
            method='VIR',
            amount=Decimal('295000.00'),
            reference='VIR-CB-20260323-001'
        )
        print(f"✓ Paiement fournisseur créé : {supplier_payment.amount} FCFA via {supplier_payment.get_method_display()}")
        
        # Vérifier les écritures créées
        entries = Entry.objects.filter(reference__startswith=f"SP-{supplier_inv.pk:06d}")
        print(f"✓ Écritures créées: {entries.count()}")
        for entry in entries:
            print(f"  - {entry.reference}: {entry.account.code} ({entry.account.name})")
            print(f"    Débit: {entry.debit} | Crédit: {entry.credit}")
        
    except Exception as e:
        print(f"✗ Erreur: {str(e)}")
    
    print("\n")
    
    # 5. AFFICHER LES TOTAUX PAR COMPTE
    print("5️⃣  RÉSUMÉ DES ÉCRITURES PAR COMPTE")
    print("-" * 80)
    
    try:
        accounts = Account.objects.all()
        for account in accounts:
            debits = account.entry_set.aggregate(total=django.db.models.Sum('debit'))['total'] or Decimal('0')
            credits = account.entry_set.aggregate(total=django.db.models.Sum('credit'))['total'] or Decimal('0')
            
            if debits > 0 or credits > 0:
                balance = debits - credits
                print(f"\nCompte {account.code} - {account.name}")
                print(f"  Débits total: {debits} FCFA")
                print(f"  Crédits total: {credits} FCFA")
                print(f"  Solde: {balance} FCFA")
    
    except Exception as e:
        print(f"✗ Erreur: {str(e)}")
    
    print("\n" + "="*80)
    print("✓ TEST TERMINÉ - Vérifiez dans Admin → Comptabilité → Écritures")
    print("="*80 + "\n")


if __name__ == '__main__':
    import django.db.models
    test_automatic_accounting()
