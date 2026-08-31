from decimal import Decimal
import uuid

from django.db import models
from django.utils import timezone


def _appro_reference():
	now = timezone.now()
	return f"AHL-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"


def _vente_reference():
	now = timezone.now()
	return f"VHL-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"


class TypeHuile(models.TextChoices):
	MOTEUR = 'MOTEUR', 'Huile moteur'
	HYDRAULIQUE = 'HYDRAULIQUE', 'Huile hydraulique'
	TRANSMISSION = 'TRANSMISSION', 'Huile transmission'
	FREIN = 'FREIN', 'Liquide de frein'
	AUTRE = 'AUTRE', 'Autre'


class ModeReglement(models.TextChoices):
	ESPECES = 'ESP', 'Espèces'
	ORANGE_MONEY = 'OM', 'Orange Money'
	WAVE = 'WAV', 'Wave'
	CHEQUE = 'CHQ', 'Chèque'
	VIREMENT = 'VIR', 'Virement'
	CREDIT = 'CREDIT', 'Crédit'


class ProduitHuile(models.Model):
	nom = models.CharField(max_length=160, verbose_name='Nom produit')
	marque = models.CharField(max_length=120, verbose_name='Marque')
	type_huile = models.CharField(max_length=20, choices=TypeHuile.choices, verbose_name='Type d\'huile')
	viscosite = models.CharField(max_length=50, blank=True, verbose_name='Viscosité')
	contenance_litres = models.DecimalField(max_digits=6, decimal_places=2, verbose_name='Contenance (L)')
	stock_unites = models.PositiveIntegerField(default=0, verbose_name='Stock unités')
	stock_alerte = models.PositiveIntegerField(default=6, verbose_name='Seuil d\'alerte')
	prix_achat_unitaire = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Prix achat unitaire (FCFA)')
	prix_vente_unitaire = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Prix vente unitaire (FCFA)')
	actif = models.BooleanField(default=True, verbose_name='Actif')

	class Meta:
		verbose_name = 'Produit huile'
		verbose_name_plural = 'Produits huile'
		ordering = ['type_huile', 'marque', 'nom']

	def __str__(self):
		return f"{self.marque} {self.nom}"

	@property
	def stock_total_litres(self):
		return Decimal(self.stock_unites) * self.contenance_litres

	@property
	def en_alerte(self):
		return self.stock_unites <= self.stock_alerte


class ApprovisionnementHuile(models.Model):
	reference = models.CharField(max_length=30, unique=True, default=_appro_reference, verbose_name='Référence bon')
	produit = models.ForeignKey(ProduitHuile, on_delete=models.PROTECT, related_name='approvisionnements', verbose_name='Produit')
	date = models.DateTimeField(default=timezone.now, verbose_name='Date de livraison')
	quantite_unites = models.PositiveIntegerField(verbose_name='Unités reçues')
	prix_achat_unitaire = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Prix achat unitaire (FCFA)')
	montant_total = models.DecimalField(max_digits=12, decimal_places=2, editable=False, default=Decimal('0.00'), verbose_name='Montant total (FCFA)')
	fournisseur = models.CharField(max_length=200, verbose_name='Fournisseur')
	mode_reglement = models.CharField(max_length=10, choices=ModeReglement.choices, default=ModeReglement.ESPECES, verbose_name='Mode de règlement')
	notes = models.TextField(blank=True, verbose_name='Notes')
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		verbose_name = 'Approvisionnement huile'
		verbose_name_plural = 'Approvisionnements huile'
		ordering = ['-date']

	def save(self, *args, **kwargs):
		self.montant_total = Decimal(self.quantite_unites) * self.prix_achat_unitaire
		is_new = self.pk is None
		super().save(*args, **kwargs)
		if is_new:
			ProduitHuile.objects.filter(pk=self.produit_id).update(
				stock_unites=models.F('stock_unites') + self.quantite_unites,
				prix_achat_unitaire=self.prix_achat_unitaire,
			)

	def __str__(self):
		return f"{self.reference} - {self.produit}"


class VenteHuile(models.Model):
	reference = models.CharField(max_length=30, unique=True, default=_vente_reference, verbose_name='Référence')
	produit = models.ForeignKey(ProduitHuile, on_delete=models.PROTECT, related_name='ventes', verbose_name='Produit')
	date = models.DateTimeField(default=timezone.now, verbose_name='Date')
	quantite_unites = models.PositiveIntegerField(verbose_name='Quantité vendue')
	prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Prix unitaire (FCFA)')
	montant_total = models.DecimalField(max_digits=12, decimal_places=2, editable=False, default=Decimal('0.00'), verbose_name='Montant total (FCFA)')
	mode_paiement = models.CharField(max_length=10, choices=ModeReglement.choices, default=ModeReglement.ESPECES, verbose_name='Mode de paiement')
	client_info = models.CharField(max_length=200, blank=True, verbose_name='Client')
	immatriculation = models.CharField(max_length=30, blank=True, verbose_name='Immatriculation')
	vendeur = models.ForeignKey('vendeurs.Vendeur', on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Vendeur')
	notes = models.TextField(blank=True, verbose_name='Notes')
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		verbose_name = 'Vente huile'
		verbose_name_plural = 'Ventes huile'
		ordering = ['-date']

	def save(self, *args, **kwargs):
		self.montant_total = Decimal(self.quantite_unites) * self.prix_unitaire
		is_new = self.pk is None
		super().save(*args, **kwargs)
		if is_new:
			ProduitHuile.objects.filter(pk=self.produit_id).update(
				stock_unites=models.F('stock_unites') - self.quantite_unites
			)

	def __str__(self):
		return f"{self.reference} - {self.produit}"


class ReleveJournalierHuile(models.Model):
	class Statut(models.TextChoices):
		OUVERT = 'OUVERT', 'Ouvert'
		CLOTURE = 'CLOTURE', 'Clôturé'

	produit = models.ForeignKey(ProduitHuile, on_delete=models.PROTECT, related_name='releves', verbose_name='Produit')
	date = models.DateField(default=timezone.localdate, verbose_name='Date')
	quantite_unites = models.PositiveIntegerField(default=0, verbose_name='Unités vendues')
	litres_vendus = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'), verbose_name='Litres vendus')
	montant_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Montant total (FCFA)')
	statut = models.CharField(max_length=10, choices=Statut.choices, default=Statut.OUVERT, verbose_name='Statut')
	notes = models.TextField(blank=True, verbose_name='Notes')

	class Meta:
		verbose_name = 'Relevé journalier huile'
		verbose_name_plural = 'Relevés journaliers huile'
		ordering = ['-date', 'produit__nom']
		unique_together = [('produit', 'date')]

	def cloture(self):
		ventes = VenteHuile.objects.filter(produit=self.produit, date__date=self.date).aggregate(
			total_quantite=models.Sum('quantite_unites'),
			total_montant=models.Sum('montant_total'),
		)
		self.quantite_unites = ventes['total_quantite'] or 0
		self.litres_vendus = Decimal(self.quantite_unites) * self.produit.contenance_litres
		self.montant_total = ventes['total_montant'] or Decimal('0.00')
		self.statut = self.Statut.CLOTURE
		self.save()

	def __str__(self):
		return f"{self.produit} - {self.date}"

# Create your models here.
