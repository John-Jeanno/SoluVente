from django.db import models
from django.utils import timezone
import uuid

def generate_invoice_number():
    """Génère un numéro de facture unique au format FR-YYYYMM-XXXXX"""
    from datetime import datetime
    now = timezone.now()
    prefix = now.strftime("FR-%Y%m")
    # Utiliser un ID court et unique
    unique_id = str(uuid.uuid4().hex[:5]).upper()
    return f"{prefix}-{unique_id}"

def generate_credit_note_number():
    """Génère un numéro d'avoir unique au format AV-YYYYMM-XXXXX"""
    from datetime import datetime
    now = timezone.now()
    prefix = now.strftime("AV-%Y%m")
    # Utiliser un ID court et unique
    unique_id = str(uuid.uuid4().hex[:5]).upper()
    return f"{prefix}-{unique_id}"


class PaymentMethod(models.TextChoices):
    ESPECES = "ESP", "Espèces"
    CB = "CB", "Carte bancaire"
    CHEQUE = "CHQ", "Chèque"
    ORANGE_MONEY = "OM", "Orange Money"
    WAVE = "WAV", "Wave"
    MIXTE = "MIX", "Mixte"


class Sale(models.Model):
    customer = models.ForeignKey('clients.Customer', on_delete=models.CASCADE, verbose_name="Client", null=True, blank=True)
    vendeur = models.ForeignKey('vendeurs.Vendeur', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Vendeur")
    date = models.DateTimeField(auto_now_add=True, verbose_name="Date")
    total = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Total")
    status = models.CharField(max_length=20, default="OUVERTE", verbose_name="Statut")

    class Meta:
        verbose_name = "Vente"
        verbose_name_plural = "Ventes"

    def __str__(self):
        if self.customer:
            return f"Vente {self.id} - {self.customer.name}"
        else:
            return f"Vente {self.id} - Comptant"


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, verbose_name="Vente")
    product = models.ForeignKey('inventaire.Product', on_delete=models.CASCADE, verbose_name="Produit")
    quantity = models.IntegerField(verbose_name="Quantité")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix")

    class Meta:
        verbose_name = "Article de vente"
        verbose_name_plural = "Articles de vente"

    @property
    def total_price(self):
        return self.quantity * self.price

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"


class Payment(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, verbose_name="Vente")
    method = models.CharField(max_length=3, choices=PaymentMethod.choices, verbose_name="Mode de paiement")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Montant")
    phone_number = models.CharField(max_length=20, blank=True, null=True, verbose_name="N° de téléphone (Orange Money / Wave)")
    transaction_id = models.CharField(max_length=100, blank=True, null=True, verbose_name="ID de transaction (Wave)")

    class Meta:
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"

    def __str__(self):
        return f"{self.get_method_display()} - {self.amount}"


class RealInvoice(models.Model):
    sale = models.OneToOneField(Sale, on_delete=models.CASCADE, verbose_name="Vente")
    date = models.DateTimeField(auto_now_add=True, verbose_name="Date")
    number = models.CharField(max_length=50, unique=True, default=generate_invoice_number, verbose_name="Numéro de facture")

    class Meta:
        verbose_name = "Facture Réelle"
        verbose_name_plural = "Factures Réelles"

    def __str__(self):
        return self.number


# Modèle proxy pour afficher l'historique des ventes sous "Facture"
class Invoice(Sale):
    class Meta:
        proxy = True
        verbose_name = "Facture"
        verbose_name_plural = "Factures"
        app_label = 'ventes'


class CreditNote(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, verbose_name="Vente")
    date = models.DateTimeField(auto_now_add=True, verbose_name="Date")
    number = models.CharField(max_length=50, unique=True, default=generate_credit_note_number, verbose_name="Numéro d'avoir")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Montant")

    class Meta:
        verbose_name = "Avoir"
        verbose_name_plural = "Avoirs"

    def __str__(self):
        return self.number
