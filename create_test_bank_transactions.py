#!/usr/bin/env python3
import os
import sys
import django

# Setup Django
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SoluVente.settings')
django.setup()

from comptabilite.models import BankAccount, BankTransaction
from datetime import date, timedelta
import random

def create_test_transactions():
    # Get all bank accounts
    bank_accounts = list(BankAccount.objects.all())
    print(f'BankAccounts found: {len(bank_accounts)}')

    # Sample transaction descriptions
    descriptions = [
        'Vente produits alimentaires',
        'Paiement fournisseur',
        'Commission bancaire',
        'Virement salaire',
        'Remboursement client',
        'Achat matériel',
        'Frais de transport',
        'Intérêts créditeurs',
        'Prélèvement assurance',
        'Dépôt espèces'
    ]

    # Create 20 test transactions
    created_count = 0
    for i in range(20):
        ba = random.choice(bank_accounts)
        days_ago = random.randint(0, 30)
        transaction_date = date.today() - timedelta(days=days_ago)
        amount = round(random.uniform(-5000, 10000), 2)
        description = random.choice(descriptions)
        reconciled = random.choice([True, False])

        try:
            BankTransaction.objects.create(
                bank_account=ba,
                date=transaction_date,
                description=description,
                amount=amount,
                reconciled=reconciled
            )
            created_count += 1
        except Exception as e:
            print(f'Error creating transaction {i}: {e}')

    print(f'✅ Created {created_count} test BankTransactions')
    print(f'Total BankTransactions: {BankTransaction.objects.count()}')

if __name__ == '__main__':
    create_test_transactions()