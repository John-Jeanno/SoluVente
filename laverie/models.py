from decimal import Decimal
import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def generate_lavage_reference():
    now = timezone.now()
    return f"LAV-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"


class ModePaiementLavage(models.TextChoices):
    ESPECES = 'ESP', 'Espèces'
    CB = 'CB', 'Carte bancaire'
    CHEQUE = 'CHQ', 'Chèque'
    ORANGE_MONEY = 'OM', 'Orange Money'
    WAVE = 'WAV', 'Wave'


class TypeServiceLavage(models.TextChoices):
    EXTERIEUR = 'EXTERIEUR', 'Lavage extérieur'
    INTERIEUR = 'INTERIEUR', 'Nettoyage intérieur'
    COMPLET = 'COMPLET', 'Lavage complet'
    PREMIUM = 'PREMIUM', 'Lavage premium'


class StatutLavage(models.TextChoices):
    RECU = 'RECU', 'Reçu'
    EN_COURS = 'EN_COURS', 'En cours'
    TERMINE = 'TERMINE', 'Terminé'
    LIVRE = 'LIVRE', 'Livré'


class Laveur(models.Model):
    nom_complet = models.CharField(max_length=150, verbose_name='Nom complet')
    telephone = models.CharField(max_length=20, blank=True, verbose_name='Téléphone')
    email = models.EmailField(blank=True, verbose_name='Email')
    actif = models.BooleanField(default=True, verbose_name='Actif')
    notes = models.TextField(blank=True, verbose_name='Notes')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')

    class Meta:
        verbose_name = 'Laveur'
        verbose_name_plural = 'Laveurs'
        ordering = ['nom_complet']

    def __str__(self):
        return self.nom_complet


class ProprietaireVehicule(models.Model):
    nom_complet = models.CharField(max_length=150, verbose_name='Nom complet')
    telephone = models.CharField(max_length=20, verbose_name='Téléphone')
    email = models.EmailField(blank=True, verbose_name='Email')
    adresse = models.CharField(max_length=255, blank=True, verbose_name='Adresse')
    notes = models.TextField(blank=True, verbose_name='Notes')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')

    class Meta:
        verbose_name = 'Propriétaire de véhicule'
        verbose_name_plural = 'Propriétaires de véhicules'
        ordering = ['nom_complet']

    def __str__(self):
        return self.nom_complet


class CategorieVehicule(models.Model):
    nom = models.CharField(max_length=100, unique=True, verbose_name='Catégorie')
    description = models.TextField(blank=True, verbose_name='Description')
    actif = models.BooleanField(default=True, verbose_name='Active')

    class Meta:
        verbose_name = 'Catégorie de véhicule'
        verbose_name_plural = 'Catégories de véhicules'
        ordering = ['nom']

    def __str__(self):
        return self.nom


class Vehicule(models.Model):
    proprietaire = models.ForeignKey(
        ProprietaireVehicule,
        on_delete=models.CASCADE,
        related_name='vehicules',
        verbose_name='Propriétaire',
    )
    categorie = models.ForeignKey(
        CategorieVehicule,
        on_delete=models.PROTECT,
        related_name='vehicules',
        verbose_name='Catégorie',
    )
    immatriculation = models.CharField(max_length=30, unique=True, verbose_name='Immatriculation')
    marque = models.CharField(max_length=100, verbose_name='Marque')
    modele = models.CharField(max_length=100, verbose_name='Modèle')
    couleur = models.CharField(max_length=50, blank=True, verbose_name='Couleur')
    annee = models.PositiveIntegerField(null=True, blank=True, verbose_name='Année')
    notes = models.TextField(blank=True, verbose_name='Notes')
    actif = models.BooleanField(default=True, verbose_name='Actif')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')

    class Meta:
        verbose_name = 'Véhicule'
        verbose_name_plural = 'Véhicules'
        ordering = ['immatriculation']

    def __str__(self):
        return f"{self.immatriculation} - {self.marque} {self.modele}"

    def save(self, *args, **kwargs):
        self.immatriculation = (self.immatriculation or '').strip().upper()
        super().save(*args, **kwargs)


class TarifLavage(models.Model):
    categorie = models.ForeignKey(
        CategorieVehicule,
        on_delete=models.CASCADE,
        related_name='tarifs',
        verbose_name='Catégorie véhicule',
    )
    type_service = models.CharField(
        max_length=20,
        choices=TypeServiceLavage.choices,
        verbose_name='Type de service',
    )
    prix = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Prix de lavage (FCFA)')
    duree_estimee_minutes = models.PositiveIntegerField(default=30, verbose_name='Durée estimée (minutes)')
    actif = models.BooleanField(default=True, verbose_name='Actif')

    class Meta:
        verbose_name = 'Tarif de lavage'
        verbose_name_plural = 'Tarifs de lavage'
        ordering = ['categorie__nom', 'type_service']
        constraints = [
            models.UniqueConstraint(
                fields=['categorie', 'type_service'],
                name='unique_tarif_lavage_par_categorie_service',
            )
        ]

    def __str__(self):
        return f"{self.categorie.nom} - {self.get_type_service_display()}"


class LavageVehicule(models.Model):
    reference = models.CharField(
        max_length=30,
        unique=True,
        default=generate_lavage_reference,
        verbose_name='Référence',
    )
    vehicule = models.ForeignKey(
        Vehicule,
        on_delete=models.PROTECT,
        related_name='lavages',
        verbose_name='Véhicule',
    )
    tarif = models.ForeignKey(
        TarifLavage,
        on_delete=models.PROTECT,
        related_name='lavages',
        verbose_name='Tarif appliqué',
    )
    laveur = models.ForeignKey(
        Laveur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='lavages',
        verbose_name='Laveur assigné',
    )
    date_reception = models.DateTimeField(default=timezone.now, verbose_name='Date de réception')
    date_fin = models.DateTimeField(null=True, blank=True, verbose_name='Date de fin')
    statut = models.CharField(
        max_length=20,
        choices=StatutLavage.choices,
        default=StatutLavage.RECU,
        verbose_name='Statut',
    )
    mode_paiement = models.CharField(
        max_length=3,
        choices=ModePaiementLavage.choices,
        default=ModePaiementLavage.ESPECES,
        verbose_name='Mode de paiement',
    )
    prix_applique = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Prix appliqué (FCFA)',
    )
    observations = models.TextField(blank=True, verbose_name='Observations')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')

    class Meta:
        verbose_name = 'Lavage véhicule'
        verbose_name_plural = 'Lavages véhicules'
        ordering = ['-date_reception']

    def __str__(self):
        return f"{self.reference} - {self.vehicule.immatriculation}"

    def clean(self):
        if self.tarif_id and self.vehicule_id and self.tarif.categorie_id != self.vehicule.categorie_id:
            raise ValidationError('Le tarif choisi ne correspond pas à la catégorie du véhicule.')

    def save(self, *args, **kwargs):
        if self.tarif_id and (not self.prix_applique or self.prix_applique == Decimal('0.00')):
            self.prix_applique = self.tarif.prix
        self.full_clean()
        super().save(*args, **kwargs)