from decimal import Decimal

from django.db import models


class Entrepot(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nom")
    adresse = models.CharField(max_length=250, blank=True, verbose_name="Adresse")

    class Meta:
        verbose_name = "Entrepôt"
        verbose_name_plural = "Entrepôts"

    def __str__(self):
        return self.name


class Rayon(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nom")
    entrepot = models.ForeignKey(Entrepot, on_delete=models.CASCADE, verbose_name="Entrepôt")

    class Meta:
        verbose_name = "Rayon"
        verbose_name_plural = "Rayons"

    def __str__(self):
        return f"{self.entrepot.name} - {self.name}"


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nom")

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"

    def __str__(self):
        return self.name


class Product(models.Model):
    barcode = models.CharField(max_length=64, blank=True, verbose_name="Code-barres / QR")
    name = models.CharField(max_length=100, verbose_name="Nom")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name="Catégorie")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix")
    purchase_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Prix d'achat",
    )
    sale_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Prix de vente",
    )
    stock_minimum = models.IntegerField(default=0, verbose_name="Stock minimum")

    class Meta:
        verbose_name = "Produit"
        verbose_name_plural = "Produits"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.sale_price is None and self.price is not None:
            self.sale_price = self.price
        elif self.sale_price is not None:
            self.price = self.sale_price
        super().save(*args, **kwargs)

    @property
    def unit_profit(self):
        if self.purchase_price is None:
            return None
        selling_price = self.sale_price if self.sale_price is not None else self.price
        if selling_price is None:
            return None
        return selling_price - self.purchase_price

    @property
    def profit_rate(self):
        if self.purchase_price in (None, Decimal('0.00')):
            return None
        unit_profit = self.unit_profit
        if unit_profit is None:
            return None
        return (unit_profit / self.purchase_price) * Decimal('100')

    @property
    def total_stock(self):
        """Calcule le stock total disponible pour ce produit."""
        from django.db.models import Sum
        return self.stock_set.aggregate(total=Sum('quantite'))['total'] or 0

    @property
    def is_stock_low(self):
        """Vérifie si le stock est en dessous du minimum."""
        return self.total_stock <= self.stock_minimum


class Lot(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Produit")
    numero = models.CharField(max_length=100, verbose_name="N° de lot")
    quantite = models.IntegerField(verbose_name="Quantité")
    date_expiration = models.DateField(null=True, blank=True, verbose_name="Date d'expiration")

    class Meta:
        verbose_name = "Lot"
        verbose_name_plural = "Lots"

    def __str__(self):
        return f"{self.product.name} / {self.numero}"


class Stock(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Produit")
    entrepot = models.ForeignKey(Entrepot, on_delete=models.CASCADE, verbose_name="Entrepôt")
    rayon = models.ForeignKey(Rayon, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Rayon")
    quantite = models.IntegerField(verbose_name="Quantité")

    class Meta:
        verbose_name = "Stock"
        verbose_name_plural = "Stocks"
        unique_together = ("product", "entrepot", "rayon")

    def __str__(self):
        return f"{self.product.name} @ {self.entrepot.name}: {self.quantite}"


class MouvementStock(models.Model):
    TYPE_CHOICES = [
        ("RECEPTION", "Réception"),
        ("TRANSFERT", "Transfert"),
        ("AJUSTEMENT", "Ajustement"),
        ("SORTIE_ATELIER", "Sortie atelier"),
        ("VENTE", "Vente"),
        ("CORRECTION", "Correction"),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Produit")
    quantité = models.IntegerField(verbose_name="Quantité")
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name="Type")
    date = models.DateTimeField(auto_now_add=True, verbose_name="Date")
    source_entrepot = models.ForeignKey(Entrepot, on_delete=models.SET_NULL, null=True, blank=True, related_name="mouvements_source", verbose_name="Entrepôt source")
    destination_entrepot = models.ForeignKey(Entrepot, on_delete=models.SET_NULL, null=True, blank=True, related_name="mouvements_destination", verbose_name="Entrepôt destination")
    lot = models.ForeignKey(Lot, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Lot")
    commentaire = models.TextField(blank=True, verbose_name="Commentaire")

    class Meta:
        verbose_name = "Mouvement de stock"
        verbose_name_plural = "Mouvements de stock"
        ordering = ["-date"]

    def __str__(self):
        return f"{self.get_type_display()} - {self.product.name} ({self.quantité})"