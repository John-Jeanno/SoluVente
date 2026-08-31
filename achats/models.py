from django.db import models

from inventaire.models import Product


class Supplier(models.Model):
    name = models.CharField(max_length=150, verbose_name="Nom")
    email = models.EmailField(blank=True, verbose_name="Email")
    phone = models.CharField(max_length=30, blank=True, verbose_name="Téléphone")
    address = models.TextField(blank=True, verbose_name="Adresse")
    payment_terms = models.CharField(max_length=100, blank=True, verbose_name="Conditions tarifaires")

    class Meta:
        verbose_name = "Fournisseur"
        verbose_name_plural = "Fournisseurs"

    def __str__(self):
        return self.name


class PurchaseOrder(models.Model):
    STATUS_CHOICES = [
        ("DRAFT", "Brouillon"),
        ("SENT", "Envoyé"),
        ("RECEIVED", "Reçu"),
    ]

    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, verbose_name="Fournisseur")
    date = models.DateField(auto_now_add=True, verbose_name="Date")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="DRAFT", verbose_name="Statut")
    notes = models.TextField(blank=True, verbose_name="Notes")

    class Meta:
        verbose_name = "Bon de commande"
        verbose_name_plural = "Bons de commande"

    def __str__(self):
        return f"BC-{self.id} - {self.supplier.name}"

    @property
    def total_amount(self):
        return sum((line.quantity * line.unit_price for line in self.lines.all()), 0)


class PurchaseOrderLine(models.Model):
    order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="lines", verbose_name="Commande")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Produit")
    quantity = models.IntegerField(verbose_name="Quantité")
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix unitaire")
    received_quantity = models.IntegerField(default=0, verbose_name="Quantité reçue")

    class Meta:
        verbose_name = "Ligne de commande"
        verbose_name_plural = "Lignes de commande"

    def __str__(self):
        return f"{self.product.name} x{self.quantity}"

    @property
    def total(self):
        return self.quantity * self.unit_price


class Reception(models.Model):
    order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="receptions", verbose_name="Bon de commande")
    date = models.DateField(auto_now_add=True, verbose_name="Date")
    notes = models.TextField(blank=True, verbose_name="Notes")

    class Meta:
        verbose_name = "Bon de réception"
        verbose_name_plural = "Bons de réception"

    def __str__(self):
        return f"BR-{self.id} ({self.order})"


class SupplierInvoice(models.Model):
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, verbose_name="Fournisseur")
    date = models.DateField(auto_now_add=True, verbose_name="Date")
    number = models.CharField(max_length=100, verbose_name="Numéro de facture")
    amount_ht = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, verbose_name="Montant HT")
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=18.00, verbose_name="Taux TVA (%)")
    amount_vat = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Montant TVA", blank=True, null=True)
    amount_ttc = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Montant TTC", blank=True, null=True)
    due_date = models.DateField(null=True, blank=True, verbose_name="Échéance")
    order = models.ForeignKey(PurchaseOrder, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Bon de commande")
    status = models.CharField(
        max_length=50,
        choices=[
            ('pending', 'En attente de paiement'),
            ('paid', 'Payé'),
        ],
        default='pending',
        verbose_name="Statut"
    )

    class Meta:
        verbose_name = "Facture fournisseur"
        verbose_name_plural = "Factures fournisseurs"

    def __str__(self):
        return self.number

    def save(self, *args, **kwargs):
        # Calcul automatique de la TVA et du TTC
        self.amount_vat = self.amount_ht * (self.vat_rate / 100)
        self.amount_ttc = self.amount_ht + self.amount_vat

        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new and not self.number:
            self.number = f'FACT-{self.pk:06d}'
            super().save(update_fields=['number'])

class ReorderRule(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Produit")
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, verbose_name="Fournisseur")
    threshold = models.IntegerField(verbose_name="Seuil de déclenchement")
    target = models.IntegerField(verbose_name="Quantité recommandée")

    class Meta:
        verbose_name = "Règle de réassort"
        verbose_name_plural = "Règles de réassort"

    def __str__(self):
        return f"{self.product.name} - seuil {self.threshold}"


class SupplierPayment(models.Model):
    """Modèle pour les paiements fournisseurs - Automatise les écritures comptables"""
    
    PAYMENT_METHOD_CHOICES = [
        ('ESP', 'Espèces'),
        ('CB', 'Carte bancaire'),
        ('CHQ', 'Chèque'),
        ('VIR', 'Virement'),
        ('MOM', 'Mobile Money'),
    ]
    
    supplier_invoice = models.ForeignKey(SupplierInvoice, on_delete=models.CASCADE, verbose_name="Facture fournisseur")
    date = models.DateField(auto_now_add=True, verbose_name="Date de paiement")
    method = models.CharField(max_length=3, choices=PAYMENT_METHOD_CHOICES, default='VIR', verbose_name="Mode de paiement")
    amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Montant payé")
    reference = models.CharField(max_length=100, blank=True, verbose_name="Référence de paiement")
    
    class Meta:
        verbose_name = "Paiement fournisseur"
        verbose_name_plural = "Paiements fournisseurs"
    
    def __str__(self):
        return f"Paiement {self.supplier_invoice.supplier.name} - {self.amount} FCFA"
