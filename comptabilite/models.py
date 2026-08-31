from django.db import models


class Account(models.Model):
    code = models.CharField(max_length=20, verbose_name="Compte")
    name = models.CharField(max_length=200, verbose_name="Intitulé")
    type = models.CharField(max_length=50, verbose_name="Type")

    class Meta:
        verbose_name = "Compte"
        verbose_name_plural = "Comptes"

    def __str__(self):
        return f"{self.code} - {self.name}"

    @property
    def solde(self):
        total = self.entry_set.aggregate(
            debit_sum=models.Sum('debit'),
            credit_sum=models.Sum('credit')
        )
        debit = total.get('debit_sum') or 0
        credit = total.get('credit_sum') or 0
        return debit - credit


class Journal(models.Model):
    name = models.CharField(max_length=100, verbose_name="Journal")
    code = models.CharField(max_length=10, verbose_name="Code")

    class Meta:
        verbose_name = "Journal"
        verbose_name_plural = "Journaux"

    def __str__(self):
        return f"{self.code} - {self.name}"


class Entry(models.Model):
    journal = models.ForeignKey(Journal, on_delete=models.CASCADE, verbose_name="Journal")
    date = models.DateField(verbose_name="Date")
    reference = models.CharField(max_length=100, verbose_name="Référence")
    account = models.ForeignKey(Account, on_delete=models.CASCADE, verbose_name="Compte")
    label = models.CharField(max_length=200, verbose_name="Libellé")
    debit = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Débit")
    credit = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Crédit")

    class Meta:
        verbose_name = "Écriture"
        verbose_name_plural = "Écritures"
        ordering = ["-date"]

    def __str__(self):
        return f"{self.date} {self.reference} - {self.label}"


class BankAccount(models.Model):
    name = models.CharField(max_length=150, verbose_name="Compte bancaire")
    bank_name = models.CharField(max_length=150, verbose_name="Banque")
    iban = models.CharField(max_length=34, blank=True, verbose_name="IBAN")

    class Meta:
        verbose_name = "Compte bancaire"
        verbose_name_plural = "Comptes bancaires"

    def __str__(self):
        return f"{self.bank_name} - {self.name}"

    @property
    def solde(self):
        total = self.banktransaction_set.aggregate(total=models.Sum('amount'))
        return total.get('total') or 0


class BankTransaction(models.Model):
    bank_account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, verbose_name="Compte bancaire")
    date = models.DateField(verbose_name="Date")
    description = models.CharField(max_length=200, verbose_name="Description")
    amount = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Montant")
    reconciled = models.BooleanField(default=False, verbose_name="Rapproché")

    class Meta:
        verbose_name = "Opération bancaire"
        verbose_name_plural = "Opérations bancaires"
        ordering = ["-date"]

    def __str__(self):
        return f"{self.date} - {self.amount}"


class TaxRate(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nom")
    rate = models.DecimalField(max_digits=5, decimal_places=2, verbose_name="Taux (%)")

    class Meta:
        verbose_name = "Taux de TVA"
        verbose_name_plural = "Taux de TVA"

    def __str__(self):
        return f"{self.name} ({self.rate}%)"


class TaxDeclaration(models.Model):
    period_start = models.DateField(verbose_name="Début de période")
    period_end = models.DateField(verbose_name="Fin de période")
    total_sales = models.DecimalField(max_digits=14, decimal_places=2, verbose_name="CA")
    total_tax = models.DecimalField(max_digits=14, decimal_places=2, verbose_name="TVA due")

    class Meta:
        verbose_name = "Déclaration de TVA"
        verbose_name_plural = "Déclarations de TVA"

    def __str__(self):
        return f"TVA {self.period_start} → {self.period_end}"
