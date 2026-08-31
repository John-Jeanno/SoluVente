"""
Module d'automatisation comptable pour SoluVente
Gère la création automatique des écritures comptables depuis les opérations commerciales
"""

from decimal import Decimal
from django.utils import timezone
from datetime import datetime
from .models import Account, Journal, Entry


class AccountingAutomation:
    """
    Classe centrale pour automatiser les écritures comptables (OHADA - Sénégal)
    Évite la saisie manuelle en synchronisant ventes, achats et paiements
    """

    # Comptes comptables du plan OHADA (Sénégal)
    ACCOUNTS = {
        'clients': '411',           # Clients
        'fournisseurs': '401',      # Fournisseurs
        'banque': '512',            # Banque
        'ventes': '707',            # Ventes de marchandises
        'achats': '606',            # Achats de marchandises
        'tva_collectee': '445',     # TVA collectée
        'tva_deductible': '441',    # TVA déductible
        'stock': '302',             # Marchandises (stocks)
        'variation_stock': '603',   # Variation des stocks
        'cash': '531',              # Caisse
    }

    @staticmethod
    def get_journal(code='VE'):
        """Récupère ou crée le journal des opérations"""
        journal, created = Journal.objects.get_or_create(
            code=code,
            defaults={'name': 'Journal des ventes'} if code == 'VE' else {'name': 'Journal des achats'}
        )
        return journal

    @staticmethod
    def get_account(account_code):
        """Récupère un compte par son code"""
        try:
            return Account.objects.get(code=account_code)
        except Account.DoesNotExist:
            raise ValueError(f"Compte {account_code} introuvable")

    @classmethod
    def create_sale_entry(cls, sale, date=None):
        """
        Crée les écritures comptables pour une vente COMPLÈTE :
        - Débit Clients / Crédit Ventes (HT)
        - Débit Clients / Crédit TVA collectée (TVA)
        """
        if date is None:
            date = sale.date if hasattr(sale, 'date') else timezone.now().date()

        journal = cls.get_journal('VE')
        total_ht = sale.total  # Supposé HT
        tva_rate = Decimal('18')  # TVA standard Sénégal
        tva_amount = total_ht * tva_rate / 100
        total_ttc = total_ht + tva_amount

        reference = f"VTE-{sale.pk:06d}"
        customer_name = sale.customer.name if sale.customer else "Vente au comptant"

        # Entrée 1: Débit Clients (ou Caisse si comptant) / Crédit Ventes HT
        client_account = cls.get_account(cls.ACCOUNTS['cash'] if not sale.customer else cls.ACCOUNTS['clients'])
        sales_account = cls.get_account(cls.ACCOUNTS['ventes'])

        Entry.objects.get_or_create(
            journal=journal,
            date=date,
            reference=reference,
            account=client_account,
            label=f"Vente {customer_name}",
            defaults={'debit': total_ht, 'credit': Decimal('0.00')}
        )

        Entry.objects.get_or_create(
            journal=journal,
            date=date,
            reference=reference,
            account=sales_account,
            label=f"Vente {customer_name}",
            defaults={'debit': Decimal('0.00'), 'credit': total_ht}
        )

        # Entrée 2: Débit Clients (ou Caisse) / Crédit TVA collectée
        if tva_amount > 0:
            tva_account = cls.get_account(cls.ACCOUNTS['tva_collectee'])

            Entry.objects.get_or_create(
                journal=journal,
                date=date,
                reference=f"{reference}-TVA",
                account=client_account,
                label=f"TVA vente {customer_name}",
                defaults={'debit': tva_amount, 'credit': Decimal('0.00')}
            )

            Entry.objects.get_or_create(
                journal=journal,
                date=date,
                reference=f"{reference}-TVA",
                account=tva_account,
                label=f"TVA vente {customer_name}",
                defaults={'debit': Decimal('0.00'), 'credit': tva_amount}
            )

        return {
            'total_ht': total_ht,
            'tva': tva_amount,
            'total_ttc': total_ttc,
            'entries_created': 2 if tva_amount > 0 else 1
        }

    @classmethod
    def create_payment_entry(cls, payment_method, amount, reference, date=None):
        """
        Crée l'écriture de paiement reçu :
        Débit Banque/Caisse / Crédit Clients
        """
        if date is None:
            date = timezone.now().date()

        journal = cls.get_journal('RE')  # Journal des recettes

        # Compte de réception selon le mode de paiement
        if payment_method in ['CB', 'CHQ', 'OM', 'WAV']:
            receipt_account = cls.get_account(cls.ACCOUNTS['banque'])
            method_label = payment_method
        else:  # ESPECES
            receipt_account = cls.get_account(cls.ACCOUNTS['cash'])
            method_label = 'Espèces'

        client_account = cls.get_account(cls.ACCOUNTS['clients'])

        # Débit Banque/Caisse
        Entry.objects.get_or_create(
            journal=journal,
            date=date,
            reference=reference,
            account=receipt_account,
            label=f"Encaissement {method_label}",
            defaults={'debit': amount, 'credit': Decimal('0.00')}
        )

        # Crédit Clients
        Entry.objects.get_or_create(
            journal=journal,
            date=date,
            reference=reference,
            account=client_account,
            label=f"Encaissement {method_label}",
            defaults={'debit': Decimal('0.00'), 'credit': amount}
        )

    @classmethod
    def create_supplier_invoice_entry(cls, supplier_invoice, date=None):
        """
        Crée les écritures comptables pour une facture fournisseur :
        - Débit Achats / Crédit Fournisseurs (HT)
        - Débit TVA déductible / Crédit Fournisseurs (TVA)
        """
        if date is None:
            date = supplier_invoice.date if hasattr(supplier_invoice, 'date') else timezone.now().date()

        journal = cls.get_journal('AC')  # Journal des achats

        reference = f"ACH-{supplier_invoice.pk:06d}"
        supplier_name = supplier_invoice.supplier.name

        amount_ht = supplier_invoice.amount_ht
        tva_rate = supplier_invoice.vat_rate
        tva_amount = supplier_invoice.amount_vat or (amount_ht * tva_rate / 100)

        # Entrée 1: Débit Achats / Crédit Fournisseurs (HT)
        purchases_account = cls.get_account(cls.ACCOUNTS['achats'])
        supplier_account = cls.get_account(cls.ACCOUNTS['fournisseurs'])

        Entry.objects.get_or_create(
            journal=journal,
            date=date,
            reference=reference,
            account=purchases_account,
            label=f"Achat auprès de {supplier_name}",
            defaults={'debit': amount_ht, 'credit': Decimal('0.00')}
        )

        Entry.objects.get_or_create(
            journal=journal,
            date=date,
            reference=reference,
            account=supplier_account,
            label=f"Achat auprès de {supplier_name}",
            defaults={'debit': Decimal('0.00'), 'credit': amount_ht}
        )

        # Entrée 2: Débit TVA déductible / Crédit Fournisseurs (TVA)
        if tva_amount > 0:
            tva_deduct_account = cls.get_account(cls.ACCOUNTS['tva_deductible'])

            Entry.objects.get_or_create(
                journal=journal,
                date=date,
                reference=f"{reference}-TVA",
                account=tva_deduct_account,
                label=f"TVA déductible achat {supplier_name}",
                defaults={'debit': tva_amount, 'credit': Decimal('0.00')}
            )

            Entry.objects.get_or_create(
                journal=journal,
                date=date,
                reference=f"{reference}-TVA",
                account=supplier_account,
                label=f"TVA déductible achat {supplier_name}",
                defaults={'debit': Decimal('0.00'), 'credit': tva_amount}
            )

        return {
            'amount_ht': amount_ht,
            'tva': tva_amount,
            'amount_ttc': amount_ht + tva_amount,
            'entries_created': 2 if tva_amount > 0 else 1
        }

    @classmethod
    def create_supplier_payment_entry(cls, supplier_invoice, payment_amount, payment_method, date=None):
        """
        Crée l'écriture de paiement fournisseur :
        Débit Fournisseurs / Crédit Banque/Caisse
        """
        if date is None:
            date = timezone.now().date()

        journal = cls.get_journal('DP')  # Journal des dépenses

        # Compte de paiement selon le mode
        if payment_method in ['CB', 'CHQ', 'VIR']:
            payment_account = cls.get_account(cls.ACCOUNTS['banque'])
            method_label = payment_method
        else:
            payment_account = cls.get_account(cls.ACCOUNTS['cash'])
            method_label = 'Espèces'

        supplier_account = cls.get_account(cls.ACCOUNTS['fournisseurs'])

        reference = f"PAY-{supplier_invoice.pk:06d}"
        supplier_name = supplier_invoice.supplier.name

        # Débit Fournisseurs
        Entry.objects.get_or_create(
            journal=journal,
            date=date,
            reference=reference,
            account=supplier_account,
            label=f"Paiement {supplier_name} - {method_label}",
            defaults={'debit': payment_amount, 'credit': Decimal('0.00')}
        )

        # Crédit Banque/Caisse
        Entry.objects.get_or_create(
            journal=journal,
            date=date,
            reference=reference,
            account=payment_account,
            label=f"Paiement {supplier_name} - {method_label}",
            defaults={'debit': Decimal('0.00'), 'credit': payment_amount}
        )
