from decimal import Decimal
import uuid

from django.db import models
from django.utils import timezone


def _appro_reference():
	now = timezone.now()
	return f"AGZ-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"


def _vente_reference():
	now = timezone.now()
	return f"VGZ-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"


class TypeGaz(models.TextChoices):
	BUTANE = 'BUTANE', 'Butane'
	PROPANE = 'PROPANE', 'Propane'


class ModeReglement(models.TextChoices):
	ESPECES = 'ESP', 'Espèces'
	ORANGE_MONEY = 'OM', 'Orange Money'
	WAVE = 'WAV', 'Wave'
	CHEQUE = 'CHQ', 'Chèque'
	VIREMENT = 'VIR', 'Virement'
	CREDIT = 'CREDIT', 'Crédit'


class TypeOperationGaz(models.TextChoices):
	RECHARGE = 'RECHARGE', 'Recharge sur bouteille vide'
	VENTE_COMPLETE = 'VENTE_COMPLETE', 'Vente bouteille pleine'


class FormatBouteilleGaz(models.Model):
	nom = models.CharField(max_length=120, verbose_name='Nom du format')
	type_gaz = models.CharField(max_length=10, choices=TypeGaz.choices, verbose_name='Type de gaz')
	capacite_kg = models.DecimalField(max_digits=6, decimal_places=2, verbose_name='Capacité (kg)')
	stock_plein = models.PositiveIntegerField(default=0, verbose_name='Stock bouteilles pleines')
	stock_vide = models.PositiveIntegerField(default=0, verbose_name='Stock bouteilles vides')
	stock_alerte = models.PositiveIntegerField(default=5, verbose_name='Seuil d\'alerte')
	prix_recharge = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Prix recharge (FCFA)')
	prix_bouteille_pleine = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Prix bouteille pleine (FCFA)')
	actif = models.BooleanField(default=True, verbose_name='Actif')

	class Meta:
		verbose_name = 'Format bouteille gaz'
		verbose_name_plural = 'Formats bouteilles gaz'
		ordering = ['type_gaz', 'capacite_kg', 'nom']

	def __str__(self):
		return f"{self.nom} {self.capacite_kg} kg"

	@property
	def stock_total(self):
		return self.stock_plein + self.stock_vide

	@property
	def en_alerte(self):
		return self.stock_plein <= self.stock_alerte


class ApprovisionnementGaz(models.Model):
	reference = models.CharField(max_length=30, unique=True, default=_appro_reference, verbose_name='Référence bon')
	format_bouteille = models.ForeignKey(
		FormatBouteilleGaz,
		on_delete=models.PROTECT,
		related_name='approvisionnements',
		verbose_name='Format bouteille',
	)
	date = models.DateTimeField(default=timezone.now, verbose_name='Date de livraison')
	quantite_bouteilles = models.PositiveIntegerField(verbose_name='Bouteilles reçues')
	cout_unitaire = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Coût unitaire (FCFA)')
	montant_total = models.DecimalField(max_digits=12, decimal_places=2, editable=False, default=Decimal('0.00'), verbose_name='Montant total (FCFA)')
	fournisseur = models.CharField(max_length=200, verbose_name='Fournisseur')
	mode_reglement = models.CharField(max_length=10, choices=ModeReglement.choices, default=ModeReglement.ESPECES, verbose_name='Mode de règlement')
	notes = models.TextField(blank=True, verbose_name='Notes')
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		verbose_name = 'Approvisionnement gaz'
		verbose_name_plural = 'Approvisionnements gaz'
		ordering = ['-date']

	def save(self, *args, **kwargs):
		self.montant_total = Decimal(self.quantite_bouteilles) * self.cout_unitaire
		is_new = self.pk is None
		super().save(*args, **kwargs)
		if is_new:
			FormatBouteilleGaz.objects.filter(pk=self.format_bouteille_id).update(
				stock_plein=models.F('stock_plein') + self.quantite_bouteilles
			)

	def __str__(self):
		return f"{self.reference} - {self.format_bouteille}"


class VenteGaz(models.Model):
	reference = models.CharField(max_length=30, unique=True, default=_vente_reference, verbose_name='Référence')
	format_bouteille = models.ForeignKey(
		FormatBouteilleGaz,
		on_delete=models.PROTECT,
		related_name='ventes',
		verbose_name='Format bouteille',
	)
	date = models.DateTimeField(default=timezone.now, verbose_name='Date')
	type_operation = models.CharField(max_length=20, choices=TypeOperationGaz.choices, default=TypeOperationGaz.RECHARGE, verbose_name='Type d\'opération')
	quantite_bouteilles = models.PositiveIntegerField(verbose_name='Quantité')
	prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Prix unitaire (FCFA)')
	montant_total = models.DecimalField(max_digits=12, decimal_places=2, editable=False, default=Decimal('0.00'), verbose_name='Montant total (FCFA)')
	mode_paiement = models.CharField(max_length=10, choices=ModeReglement.choices, default=ModeReglement.ESPECES, verbose_name='Mode de paiement')
	client_info = models.CharField(max_length=200, blank=True, verbose_name='Client')
	telephone_client = models.CharField(max_length=30, blank=True, verbose_name='Téléphone client')
	vendeur = models.ForeignKey('vendeurs.Vendeur', on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Vendeur')
	notes = models.TextField(blank=True, verbose_name='Notes')
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		verbose_name = 'Vente gaz'
		verbose_name_plural = 'Ventes gaz'
		ordering = ['-date']

	def save(self, *args, **kwargs):
		self.montant_total = Decimal(self.quantite_bouteilles) * self.prix_unitaire
		is_new = self.pk is None
		super().save(*args, **kwargs)
		if is_new:
			updates = {'stock_plein': models.F('stock_plein') - self.quantite_bouteilles}
			if self.type_operation == TypeOperationGaz.RECHARGE:
				updates['stock_vide'] = models.F('stock_vide') + self.quantite_bouteilles
			FormatBouteilleGaz.objects.filter(pk=self.format_bouteille_id).update(**updates)

	def __str__(self):
		return f"{self.reference} - {self.format_bouteille}"


class ReleveJournalierGaz(models.Model):
	class Statut(models.TextChoices):
		OUVERT = 'OUVERT', 'Ouvert'
		CLOTURE = 'CLOTURE', 'Clôturé'

	format_bouteille = models.ForeignKey(
		FormatBouteilleGaz,
		on_delete=models.PROTECT,
		related_name='releves',
		verbose_name='Format bouteille',
	)
	date = models.DateField(default=timezone.localdate, verbose_name='Date')
	quantite_bouteilles = models.PositiveIntegerField(default=0, verbose_name='Bouteilles vendues')
	montant_total = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Montant total (FCFA)')
	statut = models.CharField(max_length=10, choices=Statut.choices, default=Statut.OUVERT, verbose_name='Statut')
	notes = models.TextField(blank=True, verbose_name='Notes')

	class Meta:
		verbose_name = 'Relevé journalier gaz'
		verbose_name_plural = 'Relevés journaliers gaz'
		ordering = ['-date', 'format_bouteille__nom']
		unique_together = [('format_bouteille', 'date')]

	def cloture(self):
		ventes = VenteGaz.objects.filter(format_bouteille=self.format_bouteille, date__date=self.date).aggregate(
			total_quantite=models.Sum('quantite_bouteilles'),
			total_montant=models.Sum('montant_total'),
		)
		self.quantite_bouteilles = ventes['total_quantite'] or 0
		self.montant_total = ventes['total_montant'] or Decimal('0.00')
		self.statut = self.Statut.CLOTURE
		self.save()

	def __str__(self):
		return f"{self.format_bouteille} - {self.date}"

# Create your models here.
