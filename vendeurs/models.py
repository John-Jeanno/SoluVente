from django.db import models
from django.contrib.auth.models import User
from django.contrib.auth.hashers import check_password, identify_hasher, make_password
from django.utils import timezone
from decimal import Decimal
import hashlib


class Vendeur(models.Model):
    """Modèle pour gérer les vendeurs/vendeuses."""
    
    STATUT_CHOICES = [
        ('actif', 'Actif'),
        ('inactif', 'Inactif'),
        ('suspendu', 'Suspendu'),
    ]
    
    # Informations de base
    firstname = models.CharField(max_length=100, verbose_name="Prénom")
    lastname = models.CharField(max_length=100, verbose_name="Nom")
    email = models.EmailField(unique=True, verbose_name="Email")
    phone = models.CharField(max_length=20, blank=True, verbose_name="Téléphone")
    
    # Identifiants uniques pour accès POS
    username = models.CharField(max_length=50, unique=True, verbose_name="Identifiant (POS)")
    password_hash = models.CharField(max_length=255, verbose_name="Mot de passe")
    
    # Informations professionnelles
    date_embauche = models.DateField(verbose_name="Date d'embauche", default=timezone.now)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='actif', verbose_name="Statut")
    
    # Commission/Salaire
    commission_percent = models.DecimalField(
        max_digits=5, decimal_places=2, 
        default=Decimal('0.00'), 
        verbose_name="Commission (%)"
    )
    
    # Lien optionnel avec l'utilisateur Django
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Créé le")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Mis à jour le")
    
    class Meta:
        verbose_name = "Vendeur"
        verbose_name_plural = "Vendeurs"
        ordering = ['-date_embauche']
    
    def __str__(self):
        return f"{self.firstname} {self.lastname} ({self.username})"
    
    @property
    def full_name(self):
        return f"{self.firstname} {self.lastname}"
    
    def is_active(self):
        return self.statut == 'actif'

    def set_password(self, raw_password):
        """Stocke le mot de passe avec le hasher Django standard."""
        self.password_hash = make_password(raw_password)

    def check_password(self, raw_password):
        """Vérifie les mots de passe modernes et legacy (SHA256/clair)."""
        if not self.password_hash:
            return False

        # Hash Django moderne (pbkdf2, argon2, ...)
        try:
            identify_hasher(self.password_hash)
            return check_password(raw_password, self.password_hash)
        except Exception:
            pass

        # Legacy SHA256 hex
        if len(self.password_hash) == 64:
            try:
                int(self.password_hash, 16)
                return hashlib.sha256(raw_password.encode()).hexdigest() == self.password_hash
            except ValueError:
                return False

        # Legacy texte brut
        return self.password_hash == raw_password


class CaisseSession(models.Model):
    """Modèle pour gérer les sessions de caisse des vendeurs."""
    
    STATUT_CHOICES = [
        ('ouverte', 'Ouverte'),
        ('clôturée', 'Clôturée'),
        ('suspendue', 'Suspendue'),
    ]
    
    vendeur = models.ForeignKey(Vendeur, on_delete=models.CASCADE, verbose_name="Vendeur")
    
    # Ouverture
    montant_ouverture = models.DecimalField(
        max_digits=10, decimal_places=2, 
        default=Decimal('0.00'),
        verbose_name="Montant d'ouverture"
    )
    timestamp_ouverture = models.DateTimeField(auto_now_add=True, verbose_name="Heure d'ouverture")
    
    # Clôture
    montant_clôture = models.DecimalField(
        max_digits=10, decimal_places=2, 
        null=True, blank=True,
        verbose_name="Montant de clôture"
    )
    timestamp_clôture = models.DateTimeField(null=True, blank=True, verbose_name="Heure de clôture")
    
    # Informations de session
    statut = models.CharField(
        max_length=20, choices=STATUT_CHOICES, 
        default='ouverte',
        verbose_name="Statut"
    )
    
    # Notes optionnelles
    notes_ouverture = models.TextField(blank=True, verbose_name="Notes d'ouverture")
    notes_clôture = models.TextField(blank=True, verbose_name="Notes de clôture")
    
    class Meta:
        verbose_name = "Session de Caisse"
        verbose_name_plural = "Sessions de Caisse"
        ordering = ['-timestamp_ouverture']
    
    def __str__(self):
        date = self.timestamp_ouverture.strftime("%d/%m/%Y %H:%M")
        return f"{self.vendeur.full_name} - {date}"
    
    def is_open(self):
        return self.statut == 'ouverte'
    
    @property
    def montant_encaissé(self):
        """Calcule le montant encaissé (ventes de la session)."""
        from ventes.models import Sale
        return Sale.objects.filter(
            vendeur=self.vendeur,
            date__gte=self.timestamp_ouverture,
            date__lte=self.timestamp_clôture or timezone.now()
        ).aggregate(total=models.Sum('total'))['total'] or Decimal('0.00')
    
    @property
    def difference(self):
        """Calcule la différence entre montant théorique et montant réel."""
        if self.montant_clôture is None:
            return None
        montant_attendu = self.montant_ouverture + self.montant_encaissé
        return self.montant_clôture - montant_attendu


class VentesVendeur(models.Model):
    """Modèle pour tracker les ventes par vendeur."""
    
    vendeur = models.ForeignKey(Vendeur, on_delete=models.CASCADE, verbose_name="Vendeur")
    caisse_session = models.ForeignKey(
        CaisseSession, on_delete=models.SET_NULL, 
        null=True, blank=True,
        verbose_name="Session de caisse"
    )
    
    date = models.DateTimeField(auto_now_add=True, verbose_name="Date/Heure")
    montant = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Montant")
    nombre_articles = models.IntegerField(default=0, verbose_name="Nombre d'articles")
    
    # Moyen de paiement
    PAIEMENT_CHOICES = [
        ('especes', 'Espèces'),
        ('carte', 'Carte Bancaire'),
        ('cheque', 'Chèque'),
        ('virement', 'Virement'),
        ('paypal', 'PayPal'),
        ('crypto', 'Crypto-monnaie'),
    ]
    moyen_paiement = models.CharField(
        max_length=20, choices=PAIEMENT_CHOICES, 
        default='especes',
        verbose_name="Moyen de paiement"
    )
    
    class Meta:
        verbose_name = "Vente Vendeur"
        verbose_name_plural = "Ventes Vendeurs"
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.vendeur.full_name} - {self.montant} FCFA - {self.date.strftime('%d/%m/%Y %H:%M')}"
