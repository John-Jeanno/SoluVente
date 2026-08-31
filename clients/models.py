from django.db import models


class Customer(models.Model):
    TIERS = [
        ("STANDARD", "Standard"),
        ("ARGENT", "Argent"),
        ("OR", "Or"),
        ("PLATINE", "Platine"),
    ]

    name = models.CharField(max_length=100, verbose_name="Nom")
    email = models.EmailField(verbose_name="Email")
    phone = models.CharField(max_length=20, verbose_name="Téléphone")
    tier = models.CharField(max_length=20, choices=TIERS, default="STANDARD", verbose_name="Niveau")
    points = models.IntegerField(default=0, verbose_name="Points de fidélité")
    notes = models.TextField(blank=True, verbose_name="Notes")

    class Meta:
        verbose_name = "Client"
        verbose_name_plural = "Clients"

    def __str__(self):
        return self.name


class Coupon(models.Model):
    code = models.CharField(max_length=50, unique=True, verbose_name="Code")
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, verbose_name="Remise (%)")
    valid_from = models.DateField(verbose_name="Valide à partir de")
    valid_to = models.DateField(verbose_name="Valide jusqu'à")
    active = models.BooleanField(default=True, verbose_name="Actif")

    class Meta:
        verbose_name = "Coupon"
        verbose_name_plural = "Coupons"

    def __str__(self):
        return self.code


class LoyaltyCard(models.Model):
    customer = models.OneToOneField(Customer, on_delete=models.CASCADE, related_name="loyalty_card", verbose_name="Client")
    card_number = models.CharField(max_length=20, unique=True, verbose_name="Numéro de carte")
    qr_code = models.CharField(max_length=255, blank=True, verbose_name="Code QR")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Créée le")

    class Meta:
        verbose_name = "Carte de fidélité"
        verbose_name_plural = "Cartes de fidélité"

    def __str__(self):
        return f"Carte {self.card_number} - {self.customer.name}"

    def save(self, *args, **kwargs):
        if not self.card_number:
            # Générer numéro unique basé sur ID
            super().save(*args, **kwargs)
            self.card_number = f"CARD{self.id:06d}"
        if not self.qr_code:
            self.qr_code = f"https://soluvente.local/loyalty/{self.card_number}"
        super().save(*args, **kwargs)


class TierDiscount(models.Model):
    tier = models.CharField(max_length=20, unique=True, verbose_name="Niveau client")
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, verbose_name="Remise (%)")

    class Meta:
        verbose_name = "Remise par niveau"
        verbose_name_plural = "Remises par niveau"

    def __str__(self):
        return f"{self.tier} - {self.discount_percent}%"


class Newsletter(models.Model):
    name = models.CharField(max_length=150, verbose_name="Nom")
    description = models.TextField(blank=True, verbose_name="Description")
    segment_tier = models.CharField(max_length=20, blank=True, verbose_name="Segment (par tier)")
    recipients = models.ManyToManyField(Customer, verbose_name="Destinataires")
    subject = models.CharField(max_length=200, verbose_name="Sujet")
    content = models.TextField(verbose_name="Contenu")
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name="Envoyée le")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Créée le")

    class Meta:
        verbose_name = "Newsletter"
        verbose_name_plural = "Newsletters"

    def __str__(self):
        return self.name
