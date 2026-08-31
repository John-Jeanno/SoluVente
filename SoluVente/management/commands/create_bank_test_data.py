from django.core.management.base import BaseCommand
from comptabilite.models import BankAccount, BankTransaction
from datetime import date, timedelta
import random


class Command(BaseCommand):
    help = 'Create test bank transactions for demonstration'

    def handle(self, *args, **options):
        # Get all bank accounts
        accounts = list(BankAccount.objects.all())
        if not accounts:
            self.stdout.write(
                self.style.ERROR('No bank accounts found. Please create bank accounts first.')
            )
            return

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
            'Dépôt espèces',
            'Facture électricité',
            'Loyer local commercial',
            'Achat stocks',
            'Remboursement TVA',
            'Frais marketing'
        ]

        # Create 15 test transactions
        created_count = 0
        for i in range(15):
            ba = random.choice(accounts)
            days_ago = random.randint(0, 60)
            transaction_date = date.today() - timedelta(days=days_ago)
            amount = round(random.uniform(-200000, 300000), 2)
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
                self.stdout.write(
                    self.style.ERROR(f'Error creating transaction: {e}')
                )

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} test bank transactions')
        )
        self.stdout.write(
            f'Total bank transactions: {BankTransaction.objects.count()}'
        )