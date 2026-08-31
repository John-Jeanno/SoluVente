from decimal import Decimal
import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.db import transaction
from django.utils import timezone

from achats.models import Supplier
from inventaire.models import Entrepot, MouvementStock, Product, Stock
from laverie.models import Vehicule


def generate_entretien_reference():
    now = timezone.now()
    return f"ENT-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"


def generate_bon_sortie_reference():
    now = timezone.now()
    return f"BSA-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"


class CategorieTypeEntretien(models.TextChoices):
    DIAGNOSTIC = 'DIAGNOSTIC', 'Diagnostic'
    PREVENTIF = 'PREVENTIF', 'Entretien préventif'
    CORRECTIF = 'CORRECTIF', 'Entretien correctif'
    VIDANGE = 'VIDANGE', 'Vidange'
    FREINAGE = 'FREINAGE', 'Freinage'
    PNEUMATIQUE = 'PNEUMATIQUE', 'Pneumatique'
    ELECTRICITE = 'ELECTRICITE', 'Électricité'
    CARROSSERIE = 'CARROSSERIE', 'Carrosserie'
    AUTRE = 'AUTRE', 'Autre'


class PrioriteEntretien(models.TextChoices):
    BASSE = 'BASSE', 'Basse'
    NORMALE = 'NORMALE', 'Normale'
    HAUTE = 'HAUTE', 'Haute'
    URGENTE = 'URGENTE', 'Urgente'


class StatutEntretien(models.TextChoices):
    RECU = 'RECU', 'Reçu'
    DIAGNOSTIC = 'DIAGNOSTIC', 'Diagnostic en cours'
    PLANIFIE = 'PLANIFIE', 'Planifié'
    EN_COURS = 'EN_COURS', 'En cours'
    TERMINE = 'TERMINE', 'Terminé'
    LIVRE = 'LIVRE', 'Livré'


class RoleTechnicien(models.TextChoices):
    PRINCIPAL = 'PRINCIPAL', 'Principal'
    ASSISTANT = 'ASSISTANT', 'Assistant'


class StatutBonSortieAtelier(models.TextChoices):
    BROUILLON = 'BROUILLON', 'Brouillon'
    VALIDE = 'VALIDE', 'Validé'


class Technicien(models.Model):
    nom_complet = models.CharField(max_length=150, verbose_name='Nom complet')
    specialite = models.CharField(max_length=120, blank=True, verbose_name='Spécialité')
    telephone = models.CharField(max_length=20, blank=True, verbose_name='Téléphone')
    email = models.EmailField(blank=True, verbose_name='Email')
    actif = models.BooleanField(default=True, verbose_name='Actif')
    notes = models.TextField(blank=True, verbose_name='Notes')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')

    class Meta:
        verbose_name = 'Technicien'
        verbose_name_plural = 'Techniciens'
        ordering = ['nom_complet']

    def __str__(self):
        return self.nom_complet


class TypeEntretien(models.Model):
    nom = models.CharField(max_length=150, unique=True, verbose_name='Type d\'entretien')
    categorie = models.CharField(
        max_length=20,
        choices=CategorieTypeEntretien.choices,
        default=CategorieTypeEntretien.PREVENTIF,
        verbose_name='Catégorie',
    )
    description = models.TextField(blank=True, verbose_name='Description')
    duree_estimee_heures = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('1.00'),
        verbose_name='Durée estimée (heures)',
    )
    cout_base = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Coût de base main d\'oeuvre (FCFA)',
    )
    actif = models.BooleanField(default=True, verbose_name='Actif')

    class Meta:
        verbose_name = 'Type d\'entretien'
        verbose_name_plural = 'Types d\'entretien'
        ordering = ['nom']

    def __str__(self):
        return self.nom


class EntretienVehicule(models.Model):
    reference = models.CharField(
        max_length=30,
        unique=True,
        default=generate_entretien_reference,
        verbose_name='Référence',
    )
    vehicule = models.ForeignKey(
        Vehicule,
        on_delete=models.PROTECT,
        related_name='entretiens',
        verbose_name='Véhicule',
    )
    type_entretien = models.ForeignKey(
        TypeEntretien,
        on_delete=models.PROTECT,
        related_name='entretiens',
        verbose_name='Type d\'entretien',
    )
    date_reception = models.DateTimeField(default=timezone.now, verbose_name='Date de réception')
    date_prevue = models.DateField(null=True, blank=True, verbose_name='Date prévue')
    date_debut = models.DateTimeField(null=True, blank=True, verbose_name='Date de début')
    date_fin = models.DateTimeField(null=True, blank=True, verbose_name='Date de fin')
    statut = models.CharField(
        max_length=20,
        choices=StatutEntretien.choices,
        default=StatutEntretien.RECU,
        verbose_name='Statut',
    )
    priorite = models.CharField(
        max_length=10,
        choices=PrioriteEntretien.choices,
        default=PrioriteEntretien.NORMALE,
        verbose_name='Priorité',
    )
    kilometrage = models.PositiveIntegerField(null=True, blank=True, verbose_name='Kilométrage')
    description_panne = models.TextField(blank=True, verbose_name='Problème signalé')
    travaux_effectues = models.TextField(blank=True, verbose_name='Travaux effectués')
    cout_main_oeuvre = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Coût main d\'oeuvre (FCFA)',
    )
    cout_pieces = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Coût pièces (FCFA)',
    )
    observations = models.TextField(blank=True, verbose_name='Observations')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')

    class Meta:
        verbose_name = 'Entretien véhicule'
        verbose_name_plural = 'Entretiens véhicules'
        ordering = ['-date_reception']

    def __str__(self):
        return f'{self.reference} - {self.vehicule.immatriculation}'

    def clean(self):
        if self.date_prevue and self.date_prevue < self.date_reception.date():
            raise ValidationError('La date prévue ne peut pas être antérieure à la date de réception.')
        if self.date_debut and self.date_debut < self.date_reception:
            raise ValidationError('La date de début ne peut pas être antérieure à la réception.')
        if self.date_fin and self.date_debut and self.date_fin < self.date_debut:
            raise ValidationError('La date de fin doit être postérieure à la date de début.')
        if self.date_fin and not self.date_debut and self.date_fin < self.date_reception:
            raise ValidationError('La date de fin doit être postérieure à la date de réception.')

    def save(self, *args, **kwargs):
        if self.type_entretien_id and (not self.cout_main_oeuvre or self.cout_main_oeuvre == Decimal('0.00')):
            self.cout_main_oeuvre = self.type_entretien.cout_base

        now = timezone.now()
        if self.statut in [StatutEntretien.EN_COURS, StatutEntretien.TERMINE, StatutEntretien.LIVRE] and self.date_debut is None:
            self.date_debut = now
        if self.statut in [StatutEntretien.TERMINE, StatutEntretien.LIVRE] and self.date_fin is None:
            self.date_fin = now

        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def total_cout(self):
        return (self.cout_main_oeuvre or Decimal('0.00')) + self.total_cout_pieces

    @property
    def total_cout_pieces(self):
        cout_lignes = sum((piece.montant_total for piece in self.pieces.all()), Decimal('0.00'))
        return (self.cout_pieces or Decimal('0.00')) + cout_lignes

    @property
    def affectation_active(self):
        return self.affectations.filter(end_time__isnull=True).select_related('technicien').order_by('-start_time').first()

    @property
    def techniciens_affectes(self):
        techniciens = self.affectations.select_related('technicien').order_by('-start_time')
        return ', '.join(dict.fromkeys(affectation.technicien.nom_complet for affectation in techniciens))


class BonSortieAtelier(models.Model):
    reference = models.CharField(
        max_length=30,
        unique=True,
        default=generate_bon_sortie_reference,
        verbose_name='Référence',
    )
    entretien = models.ForeignKey(
        EntretienVehicule,
        on_delete=models.CASCADE,
        related_name='bons_sortie',
        verbose_name='Entretien',
    )
    fournisseur = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='bons_sortie_entretien',
        verbose_name='Fournisseur atelier',
    )
    entrepot_source = models.ForeignKey(
        Entrepot,
        on_delete=models.PROTECT,
        related_name='bons_sortie_atelier',
        verbose_name='Entrepôt source',
    )
    date_sortie = models.DateTimeField(default=timezone.now, verbose_name='Date de sortie')
    statut = models.CharField(
        max_length=12,
        choices=StatutBonSortieAtelier.choices,
        default=StatutBonSortieAtelier.BROUILLON,
        verbose_name='Statut',
    )
    notes = models.TextField(blank=True, verbose_name='Notes')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')

    class Meta:
        verbose_name = 'Bon de sortie atelier'
        verbose_name_plural = 'Bons de sortie atelier'
        ordering = ['-date_sortie', '-created_at']

    def __str__(self):
        return f'{self.reference} - {self.entretien.reference}'

    def clean(self):
        if self.pk and self.statut == StatutBonSortieAtelier.VALIDE and not self.lignes.exists():
            raise ValidationError('Un bon de sortie validé doit contenir au moins une pièce.')

    @property
    def total_quantite(self):
        return sum((ligne.quantite for ligne in self.lignes.all()), 0)

    @property
    def montant_total(self):
        return sum((ligne.montant_total for ligne in self.lignes.all()), Decimal('0.00'))

    @transaction.atomic
    def valider(self):
        if self.statut == StatutBonSortieAtelier.VALIDE:
            return

        lignes = list(self.lignes.select_related('produit'))
        if not lignes:
            raise ValidationError('Impossible de valider un bon de sortie sans ligne.')

        for ligne in lignes:
            stocks = list(
                Stock.objects.select_for_update()
                .filter(product=ligne.produit, entrepot=self.entrepot_source, quantite__gt=0)
                .order_by('id')
            )
            stock_total = sum((stock.quantite for stock in stocks), 0)
            if stock_total < ligne.quantite:
                raise ValidationError(
                    f'Stock insuffisant pour {ligne.produit.name} dans {self.entrepot_source.name}. '
                    f'Disponible: {stock_total}, demandé: {ligne.quantite}.'
                )

            quantite_restante = ligne.quantite
            for stock in stocks:
                if quantite_restante <= 0:
                    break
                sortie = min(stock.quantite, quantite_restante)
                stock.quantite -= sortie
                stock.save(update_fields=['quantite'])
                quantite_restante -= sortie

            MouvementStock.objects.create(
                product=ligne.produit,
                quantité=ligne.quantite,
                type='SORTIE_ATELIER',
                source_entrepot=self.entrepot_source,
                commentaire=f'{self.reference} - {self.entretien.reference}',
            )

        self.statut = StatutBonSortieAtelier.VALIDE
        self.save(update_fields=['statut'])


class PieceConsommee(models.Model):
    entretien = models.ForeignKey(
        EntretienVehicule,
        on_delete=models.CASCADE,
        related_name='pieces',
        verbose_name='Entretien',
    )
    bon_sortie = models.ForeignKey(
        BonSortieAtelier,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='lignes',
        verbose_name='Bon de sortie atelier',
    )
    produit = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name='consommations_entretien',
        verbose_name='Pièce / produit',
    )
    fournisseur = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='pieces_entretien',
        verbose_name='Fournisseur atelier',
    )
    quantite = models.PositiveIntegerField(default=1, verbose_name='Quantité')
    prix_unitaire = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Prix unitaire (FCFA)',
    )
    commentaire = models.TextField(blank=True, verbose_name='Commentaire')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')

    class Meta:
        verbose_name = 'Pièce consommée'
        verbose_name_plural = 'Pièces consommées'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.entretien.reference} - {self.produit.name}'

    def clean(self):
        if self.quantite <= 0:
            raise ValidationError('La quantité consommée doit être strictement positive.')
        if self.bon_sortie and self.bon_sortie.entretien_id != self.entretien_id:
            raise ValidationError('Le bon de sortie doit appartenir au même entretien.')
        if self.bon_sortie and self.bon_sortie.fournisseur_id and self.fournisseur_id is None:
            self.fournisseur = self.bon_sortie.fournisseur

    def save(self, *args, **kwargs):
        if (not self.prix_unitaire or self.prix_unitaire == Decimal('0.00')) and self.produit_id:
            self.prix_unitaire = self.produit.purchase_price or self.produit.price or Decimal('0.00')
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def montant_total(self):
        return (self.prix_unitaire or Decimal('0.00')) * self.quantite


class AffectationEntretien(models.Model):
    entretien = models.ForeignKey(
        EntretienVehicule,
        on_delete=models.CASCADE,
        related_name='affectations',
        verbose_name='Entretien',
    )
    technicien = models.ForeignKey(
        Technicien,
        on_delete=models.PROTECT,
        related_name='affectations',
        verbose_name='Technicien',
    )
    role = models.CharField(
        max_length=10,
        choices=RoleTechnicien.choices,
        default=RoleTechnicien.PRINCIPAL,
        verbose_name='Rôle',
    )
    start_time = models.DateTimeField(default=timezone.now, verbose_name='Début affectation')
    end_time = models.DateTimeField(null=True, blank=True, verbose_name='Fin affectation')
    notes = models.TextField(blank=True, verbose_name='Notes')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Mis à jour le')

    class Meta:
        verbose_name = 'Affectation entretien'
        verbose_name_plural = 'Affectations entretien'
        ordering = ['-start_time', 'entretien__reference']

    def __str__(self):
        return f'{self.entretien.reference} → {self.technicien.nom_complet}'

    def clean(self):
        if self.end_time and self.end_time < self.start_time:
            raise ValidationError('La fin d\'affectation doit être postérieure au début.')

        active_assignment = AffectationEntretien.objects.filter(
            entretien=self.entretien,
            technicien=self.technicien,
            end_time__isnull=True,
        )
        if self.pk:
            active_assignment = active_assignment.exclude(pk=self.pk)
        if self.end_time is None and active_assignment.exists():
            raise ValidationError('Ce technicien est déjà affecté activement à cet entretien.')

        active_principal = AffectationEntretien.objects.filter(
            entretien=self.entretien,
            role=RoleTechnicien.PRINCIPAL,
            end_time__isnull=True,
        )
        if self.pk:
            active_principal = active_principal.exclude(pk=self.pk)
        if self.role == RoleTechnicien.PRINCIPAL and self.end_time is None and active_principal.exists():
            raise ValidationError('Un technicien principal actif est déjà affecté à cet entretien.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def effective_end_time(self):
        return self.end_time or timezone.now()

    @property
    def duration_hours(self):
        return round((self.effective_end_time - self.start_time).total_seconds() / 3600, 2)
