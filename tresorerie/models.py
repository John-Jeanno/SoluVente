from django.db import models
from django.utils import timezone
from comptabilite.models import BankAccount, BankTransaction


class CashFlow(models.Model):
    """Suivi des mouvements de trésorerie (encaissements/décaissements)"""
    TYPE_CHOICES = [
        ("ENCAISSEMENT", "Encaissement"),
        ("DECAISSEMENT", "Décaissement"),
    ]
    
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name="Type")
    amount = models.DecimalField(max_digits=14, decimal_places=2, verbose_name="Montant")
    date = models.DateField(verbose_name="Date")
    description = models.CharField(max_length=300, verbose_name="Description")
    bank_account = models.ForeignKey(BankAccount, on_delete=models.PROTECT, verbose_name="Compte bancaire")
    reference = models.CharField(max_length=100, blank=True, verbose_name="Référence")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Mouvement de trésorerie"
        verbose_name_plural = "Mouvements de trésorerie"
        ordering = ["-date"]

    def save(self, *args, **kwargs):
        if not self.reference:
            ref_date = self.date or timezone.localdate()
            count = CashFlow.objects.filter(date=ref_date).count() + 1
            self.reference = f"CF-{ref_date.strftime('%Y%m%d')}-{count:04d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.date} - {self.type}: {self.amount} FCFA"


class BankReconciliation(models.Model):
    """Rapprochement bancaire (réconciliation des relevés vs système)"""
    bank_account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, verbose_name="Compte bancaire")
    statement_date = models.DateField(verbose_name="Date du relevé")
    statement_balance = models.DecimalField(max_digits=14, decimal_places=2, verbose_name="Solde relevé")
    system_balance = models.DecimalField(max_digits=14, decimal_places=2, verbose_name="Solde système")
    difference = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name="Différence")
    reconciled_transactions = models.ManyToManyField(BankTransaction, blank=True, verbose_name="Opérations rapprochées")
    is_reconciled = models.BooleanField(default=False, verbose_name="Rapprochement terminé")
    notes = models.TextField(blank=True, verbose_name="Notes")
    created_at = models.DateTimeField(auto_now_add=True)
    reconciled_at = models.DateTimeField(null=True, blank=True, verbose_name="Rapproché le")

    class Meta:
        verbose_name = "Rapprochement bancaire"
        verbose_name_plural = "Rapprochements bancaires"
        ordering = ["-statement_date"]
        unique_together = ("bank_account", "statement_date")

    def __str__(self):
        return f"{self.bank_account.name} - {self.statement_date}"

    def save(self, *args, **kwargs):
        """Automatise le solde système et fiabilise le statut de rapprochement."""
        if self.bank_account_id and self.statement_date:
            self.system_balance = (
                BankTransaction.objects.filter(
                    bank_account_id=self.bank_account_id,
                    date__lte=self.statement_date,
                ).aggregate(total=models.Sum('amount'))['total'] or 0
            )

        self.difference = self.system_balance - self.statement_balance

        if self.is_reconciled and self.reconciled_at is None:
            self.reconciled_at = timezone.now()
        elif not self.is_reconciled:
            self.reconciled_at = None

        super().save(*args, **kwargs)


class TreasuryForecast(models.Model):
    """Prévisions de trésorerie (cash flow projections)"""
    bank_account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, verbose_name="Compte bancaire")
    period_year = models.IntegerField(verbose_name="Année")
    period_month = models.IntegerField(verbose_name="Mois")
    projected_inflows = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name="Entrées prévues")
    projected_outflows = models.DecimalField(max_digits=14, decimal_places=2, default=0, verbose_name="Sorties prévues")
    projected_balance = models.DecimalField(max_digits=14, decimal_places=2, verbose_name="Solde prévu")
    confidence = models.CharField(
        max_length=20,
        choices=[("HAUTE", "Haute"), ("MOYENNE", "Moyenne"), ("BASSE", "Basse")],
        default="MOYENNE",
        verbose_name="Confiance"
    )
    notes = models.TextField(blank=True, verbose_name="Notes")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Prévision de trésorerie"
        verbose_name_plural = "Prévisions de trésorerie"
        ordering = ["period_year", "period_month"]
        unique_together = ("bank_account", "period_year", "period_month")

    def __str__(self):
        return f"{self.bank_account.name} - {self.period_year}-{self.period_month:02d}"

    def save(self, *args, **kwargs):
        """Auto-calcul du solde projeté"""
        self.projected_balance = (100000 - self.projected_outflows) + self.projected_inflows  # Solde initial estimé
        super().save(*args, **kwargs)
