import uuid
from decimal import Decimal

from django.db import models
from django.utils import timezone

from ventes.models import PaymentMethod


def generate_restaurant_sale_number():
    now = timezone.now()
    prefix = now.strftime('RST-%Y%m')
    unique_id = str(uuid.uuid4().hex[:5]).upper()
    return f'{prefix}-{unique_id}'


def generate_restaurant_transaction_id():
    now = timezone.now()
    prefix = now.strftime('RTP-%Y%m%d')
    unique_id = str(uuid.uuid4().hex[:8]).upper()
    return f'{prefix}-{unique_id}'


class RestaurantCategory(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Nom')
    description = models.TextField(blank=True, verbose_name='Description')
    ordre = models.PositiveIntegerField(default=0, verbose_name='Ordre')
    actif = models.BooleanField(default=True, verbose_name='Actif')

    class Meta:
        verbose_name = 'Catégorie restaurant'
        verbose_name_plural = 'Catégories restaurant'
        ordering = ('ordre', 'name')

    def __str__(self):
        return self.name


class RestaurantProduct(models.Model):
    category = models.ForeignKey(
        RestaurantCategory,
        on_delete=models.PROTECT,
        related_name='products',
        verbose_name='Catégorie',
    )
    name = models.CharField(max_length=120, verbose_name='Nom')
    description = models.TextField(blank=True, verbose_name='Description')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Prix de vente')
    image = models.ImageField(upload_to='restaurant/products/', blank=True, null=True, verbose_name='Image')
    ordre = models.PositiveIntegerField(default=0, verbose_name='Ordre')
    actif = models.BooleanField(default=True, verbose_name='Actif')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Mis à jour le')

    class Meta:
        verbose_name = 'Produit restaurant'
        verbose_name_plural = 'Produits restaurant'
        ordering = ('category_id', 'ordre', 'name')

    def __str__(self):
        return self.name

    @property
    def display_price(self):
        return self.price or Decimal('0.00')


class RestaurantTable(models.Model):
    class Status(models.TextChoices):
        LIBRE = 'LIBRE', 'Libre'
        OCCUPEE = 'OCCUPEE', 'Occupee'
        RESERVEE = 'RESERVEE', 'Reservee'
        HORS_SERVICE = 'HORS_SERVICE', 'Hors service'

    name = models.CharField(max_length=50, unique=True, verbose_name='Nom')
    seats = models.PositiveIntegerField(default=4, verbose_name='Nombre de places')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.LIBRE, verbose_name='Statut')
    actif = models.BooleanField(default=True, verbose_name='Actif')
    notes = models.CharField(max_length=255, blank=True, verbose_name='Notes')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Cree le')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Mis a jour le')

    class Meta:
        verbose_name = 'Table restaurant'
        verbose_name_plural = 'Tables restaurant'
        ordering = ('name',)

    def __str__(self):
        return self.name


class RestaurantSale(models.Model):
    reference = models.CharField(
        max_length=32,
        unique=True,
        default=generate_restaurant_sale_number,
        verbose_name='Référence',
    )
    vendeur = models.ForeignKey(
        'vendeurs.Vendeur',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restaurant_sales',
        verbose_name='Vendeur',
    )
    caisse_session = models.ForeignKey(
        'vendeurs.CaisseSession',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='restaurant_sales',
        verbose_name='Session de caisse',
    )
    table = models.ForeignKey(
        'restaurant.RestaurantTable',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sales',
        verbose_name='Table',
    )
    date = models.DateTimeField(auto_now_add=True, verbose_name='Date')
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='Total')
    status = models.CharField(max_length=20, default='CLOTUREE', verbose_name='Statut')
    notes = models.TextField(blank=True, verbose_name='Notes')

    class Meta:
        verbose_name = 'Vente restaurant'
        verbose_name_plural = 'Ventes restaurant'
        ordering = ('-date', '-id')

    def __str__(self):
        return self.reference

    def refresh_total(self, save=True):
        total = sum((item.total_price for item in self.items.all()), Decimal('0.00'))
        self.total = total
        if save:
            self.save(update_fields=['total'])
        return total


class RestaurantSaleItem(models.Model):
    sale = models.ForeignKey(
        RestaurantSale,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Vente',
    )
    product = models.ForeignKey(
        RestaurantProduct,
        on_delete=models.PROTECT,
        related_name='sale_items',
        verbose_name='Produit',
    )
    quantity = models.PositiveIntegerField(default=1, verbose_name='Quantité')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Prix')

    class Meta:
        verbose_name = 'Article de vente restaurant'
        verbose_name_plural = 'Articles de vente restaurant'

    @property
    def total_price(self):
        return self.quantity * self.price

    def __str__(self):
        return f'{self.quantity} x {self.product.name}'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.sale_id:
            self.sale.refresh_total()

    def delete(self, *args, **kwargs):
        sale = self.sale if self.sale_id else None
        super().delete(*args, **kwargs)
        if sale is not None:
            sale.refresh_total()


class RestaurantPayment(models.Model):
    sale = models.ForeignKey(
        RestaurantSale,
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name='Vente',
    )
    method = models.CharField(max_length=3, choices=PaymentMethod.choices, verbose_name='Mode de paiement')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Montant')
    phone_number = models.CharField(max_length=20, blank=True, null=True, verbose_name='N° de téléphone')
    transaction_id = models.CharField(max_length=100, blank=True, null=True, verbose_name='ID de transaction')
    date = models.DateTimeField(auto_now_add=True, verbose_name='Date')

    class Meta:
        verbose_name = 'Paiement restaurant'
        verbose_name_plural = 'Paiements restaurant'
        ordering = ('-date', '-id')

    def __str__(self):
        return f'{self.get_method_display()} - {self.amount}'

    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = generate_restaurant_transaction_id()
        super().save(*args, **kwargs)
