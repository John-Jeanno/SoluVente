#!/usr/bin/env python3
import os
import sys
import django
from datetime import date, timedelta

# Setup Django
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SoluVente.settings')
django.setup()

from comptabilite.models import BankAccount, BankTransaction

def add_test_transactions():
    # Get all bank accounts
    accounts = list(BankAccount.objects.all())
    print(f'Found {len(accounts)} bank accounts')

    # Create diverse test transactions
    test_data = [
        (accounts[0], date.today(), 'Salaire employé', 250000.00, True),
        (accounts[0], date.today() - timedelta(days=1), 'Paiement fournisseur légumes', -150000.00, False),
        (accounts[1] if len(accounts) > 1 else accounts[0], date.today() - timedelta(days=2), 'Vente caisse', 75000.00, True),
        (accounts[0], date.today() - timedelta(days=3), 'Frais bancaires', -2500.00, True),
        (accounts[1] if len(accounts) > 1 else accounts[0], date.today() - timedelta(days=5), 'Intérêts créditeurs', 1250.00, False),
        (accounts[0], date.today() - timedelta(days=7), 'Achat matériel bureau', -45000.00, True),
        (accounts[1] if len(accounts) > 1 else accounts[0], date.today() - timedelta(days=10), 'Remboursement client', 32000.00, False),
    ]

    created = 0
    for ba, dt, desc, amt, rec in test_data:
        try:
            BankTransaction.objects.create(
                bank_account=ba,
                date=dt,
                description=desc,
                amount=amt,
                reconciled=rec
            )
            created += 1
            print(f'Created: {desc} - {amt} FCFA')
        except Exception as e:
            print(f'Error creating {desc}: {e}')

    print(f'✅ Created {created} additional test transactions')
    print(f'Total BankTransactions: {BankTransaction.objects.count()}')

if __name__ == '__main__':
    add_test_transactions()