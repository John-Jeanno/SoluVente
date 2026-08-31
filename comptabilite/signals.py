"""
Signaux Django pour automatiser les écritures comptables (OHADA - Sénégal)

- Ventes → Écritures clients
- Paiements → Écritures de trésorerie
- Factures fournisseurs → Écritures achats
- Paiements fournisseurs → Écritures de dépenses
"""

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.apps import apps
from decimal import Decimal
from .accounting_automation import AccountingAutomation


@receiver(post_save, sender='ventes.Sale')
def create_accounting_entry_on_sale(sender, instance, created, **kwargs):
    """
    Signal: quand une vente est créée ou modifiée
    Déclenche la création automatique des écritures comptables
    """
    if created:
        try:
            result = AccountingAutomation.create_sale_entry(instance)
            print(f"✓ Écritures vente créées : {result['entries_created']} entrées")
            print(f"  Montant HT: {result['total_ht']} FCFA")
            print(f"  TVA: {result['tva']} FCFA")
            print(f"  Total TTC: {result['total_ttc']} FCFA")
        except Exception as e:
            print(f"✗ Erreur lors de la création des écritures de vente: {str(e)}")


@receiver(post_save, sender='ventes.Payment')
def create_accounting_entry_on_payment(sender, instance, created, **kwargs):
    """
    Signal: quand un paiement client est reçu
    Crée l'écriture de trésorerie (Banque/Caisse → Clients)
    """
    if created:
        try:
            reference = f"PY-{instance.sale.pk:06d}-{instance.pk}"
            AccountingAutomation.create_payment_entry(
                payment_method=instance.method,
                amount=instance.amount,
                reference=reference,
                date=instance.sale.date.date() if hasattr(instance.sale.date, 'date') else instance.sale.date
            )
            print(f"✓ Paiement enregistré : {instance.amount} FCFA via {instance.get_method_display()}")
        except Exception as e:
            print(f"✗ Erreur lors de l'enregistrement du paiement: {str(e)}")


@receiver(post_save, sender='achats.SupplierInvoice')
def create_accounting_entry_on_supplier_invoice(sender, instance, created, **kwargs):
    """
    Signal: quand une facture fournisseur est créée
    Crée les écritures d'achat et de TVA déductible
    """
    if created:
        try:
            result = AccountingAutomation.create_supplier_invoice_entry(instance)
            print(f"✓ Écritures achat créées : {result['entries_created']} entrées")
            print(f"  Montant HT: {result['amount_ht']} FCFA")
            print(f"  TVA: {result['tva']} FCFA")
            print(f"  Total TTC: {result['amount_ttc']} FCFA")
        except Exception as e:
            print(f"✗ Erreur lors de la création des écritures d'achat: {str(e)}")


# Signal optionnel pour paiement fournisseur (si vous avez un modèle SupplierPayment)
def connect_supplier_payment_signal():
    """
    Connecte le signal pour les paiements fournisseurs
    À activer si vous avez un modèle pour les paiements fournisseurs
    """
    try:
        SupplierPayment = apps.get_model('achats', 'SupplierPayment')
        
        @receiver(post_save, sender=SupplierPayment)
        def create_accounting_entry_on_supplier_payment(sender, instance, created, **kwargs):
            if created:
                try:
                    reference = f"SP-{instance.supplier_invoice.pk:06d}-{instance.pk}"
                    AccountingAutomation.create_supplier_payment_entry(
                        instance.supplier_invoice,
                        instance.amount,
                        instance.method,
                        date=instance.date if hasattr(instance, 'date') else None
                    )
                    print(f"✓ Paiement fournisseur enregistré : {instance.amount} FCFA")
                except Exception as e:
                    print(f"✗ Erreur lors de l'enregistrement du paiement fournisseur: {str(e)}")
    except LookupError:
        pass  # Modèle n'existe pas encore
