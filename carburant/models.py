from decimal import Decimal
import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Count, Q, Sum
from django.utils import timezone


def _bon_reference():
    """Génère une référence de bon unique : APP-YYYYMM-XXXXX"""
    now = timezone.now()
    return "APP-{}-{}".format(now.strftime("%Y%m"), uuid.uuid4().hex[:6].upper())


def _vente_reference():
    """Génère une référence de vente carburant : VCA-YYYYMMDD-XXXX"""
    now = timezone.now()
    return "VCA-{}-{}".format(now.strftime("%Y%m%d"), uuid.uuid4().hex[:4].upper())


class TypeCarburant(models.TextChoices):
    SUPER = "SUPER", "Super (Essence)"
    DIESEL = "DIESEL", "Diesel (Gasoil)"


class ModeReglement(models.TextChoices):
    ESPECES = "ESP", "Espèces"
    ORANGE_MONEY = "OM", "Orange Money"
    WAVE = "WAV", "Wave"
    CHEQUE = "CHQ", "Chèque"
    VIREMENT = "VIR", "Virement"
    CREDIT = "CREDIT", "Crédit"


class Citerne(models.Model):
    """Cuve/réservoir de stockage pour un type de carburant."""
    nom = models.CharField(max_length=100, verbose_name="Nom de la citerne")
    type_carburant = models.CharField(
        max_length=10, choices=TypeCarburant.choices, verbose_name="Type de carburant"
    )
    capacite_litres = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name="Capacité (litres)"
    )
    stock_actuel_litres = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00"),
        verbose_name="Stock actuel (litres)"
    )
    seuil_alerte_litres = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("500.00"),
        verbose_name="Seuil d'alerte (litres)"
    )
    actif = models.BooleanField(default=True, verbose_name="Active")

    class Meta:
        verbose_name = "Citerne"
        verbose_name_plural = "Citernes"
        ordering = ["type_carburant", "nom"]

    def __str__(self):
        return f"{self.nom} ({self.get_type_carburant_display()}) — {self.stock_actuel_litres} L"

    @property
    def taux_remplissage(self):
        if self.capacite_litres > 0:
            return round((self.stock_actuel_litres / self.capacite_litres) * 100, 1)
        return 0

    @property
    def en_alerte(self):
        return self.stock_actuel_litres <= self.seuil_alerte_litres


class Pompe(models.Model):
    """Pompe de distribution liée à une citerne."""
    nom = models.CharField(max_length=100, verbose_name="Nom / Numéro de pompe")
    citerne = models.ForeignKey(
        Citerne, on_delete=models.PROTECT, related_name="pompes", verbose_name="Citerne"
    )
    index_compteur = models.DecimalField(
        max_digits=12, decimal_places=3, default=Decimal("0.000"),
        verbose_name="Index compteur actuel (L)"
    )
    actif = models.BooleanField(default=True, verbose_name="Active")

    class Meta:
        verbose_name = "Pompe"
        verbose_name_plural = "Pompes"
        ordering = ["citerne__type_carburant", "nom"]

    def __str__(self):
        return f"{self.nom} — {self.citerne.get_type_carburant_display()}"

    @property
    def affectation_active(self):
        return self.affectations.filter(end_time__isnull=True).select_related("pompiste").order_by("-start_time").first()

    @property
    def pompiste_actuel(self):
        affectation = self.affectation_active
        return affectation.pompiste if affectation else None


class PompeAffectation(models.Model):
    """Affectation d'une pompe à un pompiste pour une plage horaire donnée."""

    pompe = models.ForeignKey(
        Pompe, on_delete=models.PROTECT, related_name="affectations", verbose_name="Pompe"
    )
    pompiste = models.ForeignKey(
        'vendeurs.Vendeur', on_delete=models.PROTECT, related_name="affectations_pompe",
        verbose_name="Pompiste"
    )
    start_time = models.DateTimeField(default=timezone.now, verbose_name="Heure de démarrage")
    end_time = models.DateTimeField(null=True, blank=True, verbose_name="Heure de fin")
    notes = models.TextField(blank=True, verbose_name="Notes")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Affectation pompe"
        verbose_name_plural = "Affectations pompes"
        ordering = ["-start_time", "pompe__nom"]

    def __str__(self):
        return f"{self.pompe.nom} → {self.pompiste.full_name}"

    def clean(self):
        if self.end_time and self.end_time < self.start_time:
            raise ValidationError("L'heure de fin doit être postérieure à l'heure de démarrage.")
        active_conflict = PompeAffectation.objects.filter(
            pompe=self.pompe,
            end_time__isnull=True,
        )
        if self.pk:
            active_conflict = active_conflict.exclude(pk=self.pk)
        if self.end_time is None and active_conflict.exists():
            raise ValidationError("Cette pompe est déjà affectée à un pompiste actif.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def effective_end_time(self):
        return self.end_time or timezone.now()

    @property
    def is_active(self):
        return self.end_time is None

    @property
    def duration_hours(self):
        end_time = self.effective_end_time
        return round((end_time - self.start_time).total_seconds() / 3600, 2)

    def ventes_queryset(self):
        end_time = self.effective_end_time
        return VenteCarburant.objects.filter(
            Q(affectation=self)
            | Q(
                affectation__isnull=True,
                pompe=self.pompe,
                vendeur=self.pompiste,
                date__gte=self.start_time,
                date__lte=end_time,
            )
        )

    def sales_summary(self, start_date=None, end_date=None):
        ventes = self.ventes_queryset()
        if start_date:
            ventes = ventes.filter(date__date__gte=start_date)
        if end_date:
            ventes = ventes.filter(date__date__lte=end_date)
        data = ventes.aggregate(
            nb_ventes=Count("id"),
            total_litres=Sum("litres_vendus"),
            total_montant=Sum("montant_total"),
        )
        return {
            "nb_ventes": data["nb_ventes"] or 0,
            "total_litres": data["total_litres"] or Decimal("0.000"),
            "total_montant": data["total_montant"] or Decimal("0.00"),
        }

    def overlaps_period(self, start_date, end_date):
        assignment_start = timezone.localtime(self.start_time).date()
        assignment_end = timezone.localtime(self.effective_end_time).date()
        return assignment_start <= end_date and assignment_end >= start_date


class Approvisionnement(models.Model):
    """Livraison de carburant — recharge le stock d'une citerne."""
    reference = models.CharField(
        max_length=30, unique=True, default=_bon_reference,
        verbose_name="Référence bon"
    )
    citerne = models.ForeignKey(
        Citerne, on_delete=models.PROTECT, related_name="approvisionnements",
        verbose_name="Citerne"
    )
    date = models.DateTimeField(default=timezone.now, verbose_name="Date de livraison")
    litres_livres = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name="Litres livrés"
    )
    prix_achat_litre = models.DecimalField(
        max_digits=8, decimal_places=2, verbose_name="Prix d'achat / litre (FCFA)"
    )
    montant_total = models.DecimalField(
        max_digits=12, decimal_places=2, editable=False, default=Decimal("0.00"),
        verbose_name="Montant total (FCFA)"
    )
    fournisseur = models.CharField(max_length=200, verbose_name="Fournisseur")
    mode_reglement = models.CharField(
        max_length=10, choices=ModeReglement.choices, default=ModeReglement.ESPECES,
        verbose_name="Mode de règlement"
    )
    notes = models.TextField(blank=True, verbose_name="Notes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Approvisionnement"
        verbose_name_plural = "Approvisionnements"
        ordering = ["-date"]

    def save(self, *args, **kwargs):
        self.montant_total = self.litres_livres * self.prix_achat_litre
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new:
            # Incrémenter le stock de la citerne
            Citerne.objects.filter(pk=self.citerne_id).update(
                stock_actuel_litres=models.F("stock_actuel_litres") + self.litres_livres
            )

    def __str__(self):
        return f"{self.reference} — {self.litres_livres} L ({self.citerne})"


class VenteCarburant(models.Model):
    """Transaction de vente de carburant à un client."""
    reference = models.CharField(
        max_length=30, unique=True, default=_vente_reference,
        verbose_name="Référence"
    )
    pompe = models.ForeignKey(
        Pompe, on_delete=models.PROTECT, related_name="ventes", verbose_name="Pompe"
    )
    affectation = models.ForeignKey(
        "PompeAffectation", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="ventes", verbose_name="Affectation pompe"
    )
    date = models.DateTimeField(default=timezone.now, verbose_name="Date")
    litres_vendus = models.DecimalField(
        max_digits=10, decimal_places=3, verbose_name="Litres vendus"
    )
    prix_unitaire = models.DecimalField(
        max_digits=8, decimal_places=2, verbose_name="Prix / litre (FCFA)"
    )
    montant_total = models.DecimalField(
        max_digits=12, decimal_places=2, editable=False, default=Decimal("0.00"),
        verbose_name="Montant total (FCFA)"
    )
    mode_paiement = models.CharField(
        max_length=10, choices=ModeReglement.choices, default=ModeReglement.ESPECES,
        verbose_name="Mode de paiement"
    )
    plaque_vehicule = models.CharField(
        max_length=20, blank=True, verbose_name="Plaque véhicule"
    )
    client_info = models.CharField(
        max_length=200, blank=True, verbose_name="Info client (optionnel)"
    )
    vendeur = models.ForeignKey(
        'vendeurs.Vendeur', on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name="Vendeur / Pompiste"
    )
    notes = models.TextField(blank=True, verbose_name="Notes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Vente carburant"
        verbose_name_plural = "Ventes carburant"
        ordering = ["-date"]

    def save(self, *args, **kwargs):
        self.montant_total = self.litres_vendus * self.prix_unitaire
        if self.pompe_id and self.date and self.affectation_id is None:
            self.affectation = PompeAffectation.objects.filter(
                pompe_id=self.pompe_id,
                start_time__lte=self.date,
            ).filter(
                models.Q(end_time__isnull=True) | models.Q(end_time__gte=self.date)
            ).order_by("-start_time").first()
        if self.affectation and self.vendeur_id is None:
            self.vendeur = self.affectation.pompiste
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new:
            # Décrémenter le stock de la citerne via la pompe
            Citerne.objects.filter(pk=self.pompe.citerne_id).update(
                stock_actuel_litres=models.F("stock_actuel_litres") - self.litres_vendus
            )
            # Mettre à jour l'index compteur de la pompe
            Pompe.objects.filter(pk=self.pompe_id).update(
                index_compteur=models.F("index_compteur") + self.litres_vendus
            )

    def __str__(self):
        return f"{self.reference} — {self.litres_vendus} L {self.pompe.citerne.get_type_carburant_display()}"


class ReleveJournalier(models.Model):
    """Clôture journalière d'une pompe — récapitulatif fin de journée."""

    class Statut(models.TextChoices):
        OUVERT = "OUVERT", "Ouvert"
        CLOTURE = "CLOTURE", "Clôturé"

    pompe = models.ForeignKey(
        Pompe, on_delete=models.PROTECT, related_name="releves", verbose_name="Pompe"
    )
    date = models.DateField(default=timezone.localdate, verbose_name="Date")
    index_debut = models.DecimalField(
        max_digits=12, decimal_places=3, verbose_name="Index début (L)"
    )
    index_fin = models.DecimalField(
        max_digits=12, decimal_places=3, default=Decimal("0.000"),
        verbose_name="Index fin (L)"
    )
    litres_vendus = models.DecimalField(
        max_digits=10, decimal_places=3, default=Decimal("0.000"),
        verbose_name="Litres vendus (calculé)"
    )
    montant_total = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00"),
        verbose_name="Montant total (FCFA)"
    )
    statut = models.CharField(
        max_length=10, choices=Statut.choices, default=Statut.OUVERT,
        verbose_name="Statut"
    )
    notes = models.TextField(blank=True, verbose_name="Notes")

    class Meta:
        verbose_name = "Relevé journalier"
        verbose_name_plural = "Relevés journaliers"
        ordering = ["-date", "pompe"]
        unique_together = [("pompe", "date")]

    def cloture(self):
        """Clôture le relevé : calcule litres vendus et montant depuis les ventes du jour."""
        from django.db.models import Sum
        ventes = VenteCarburant.objects.filter(
            pompe=self.pompe,
            date__date=self.date
        ).aggregate(
            total_litres=Sum("litres_vendus"),
            total_montant=Sum("montant_total")
        )
        self.litres_vendus = ventes["total_litres"] or Decimal("0.000")
        self.montant_total = ventes["total_montant"] or Decimal("0.00")
        self.index_fin = self.index_debut + self.litres_vendus
        self.statut = self.Statut.CLOTURE
        self.save()

    def __str__(self):
        return f"Relevé {self.pompe} — {self.date} ({self.get_statut_display()})"
