from decimal import Decimal
from datetime import date as dt_date, datetime, time as dt_time, timedelta

from django.conf import settings
from django.db import models
from django.utils.dateparse import parse_date
from django.utils.dateparse import parse_time
from django.utils import timezone


def _next_generated_value(model_class, field_name, prefix, width=4):
    existing_values = set(
        model_class.objects.filter(**{f'{field_name}__startswith': prefix}).values_list(field_name, flat=True)
    )
    sequence = 1
    while True:
        candidate = f'{prefix}{sequence:0{width}d}'
        if candidate not in existing_values:
            return candidate
        sequence += 1


def _preserve_existing_value(instance, field_name):
    if not instance.pk:
        return None
    return instance.__class__.objects.filter(pk=instance.pk).values_list(field_name, flat=True).first()


def default_attendance_start_time():
    return dt_time(8, 0)


def default_attendance_end_time():
    return dt_time(17, 0)


class Department(models.Model):
    code = models.CharField(max_length=20, unique=True, blank=True, verbose_name='Code')
    name = models.CharField(max_length=120, verbose_name='Nom')
    description = models.TextField(blank=True, verbose_name='Description')

    class Meta:
        verbose_name = 'Département'
        verbose_name_plural = 'Départements'
        ordering = ['name']

    def __str__(self):
        return f'{self.code} - {self.name}'

    @classmethod
    def next_generated_code(cls):
        return _next_generated_value(cls, 'code', 'DEP-', width=3)

    def save(self, *args, **kwargs):
        self.code = (self.code or '').strip()
        if not self.code:
            self.code = _preserve_existing_value(self, 'code') or self.next_generated_code()
        super().save(*args, **kwargs)


class ContractType(models.Model):
    code = models.CharField(max_length=20, unique=True, blank=True, verbose_name='Code')
    name = models.CharField(max_length=120, verbose_name='Nom')
    default_duration_months = models.PositiveIntegerField(null=True, blank=True, verbose_name='Durée par défaut (mois)')
    renewable = models.BooleanField(default=True, verbose_name='Renouvelable')
    description = models.TextField(blank=True, verbose_name='Description')

    class Meta:
        verbose_name = 'Type de contrat'
        verbose_name_plural = 'Types de contrat'
        ordering = ['name']

    def __str__(self):
        return self.name

    @classmethod
    def next_generated_code(cls):
        return _next_generated_value(cls, 'code', 'CT-', width=3)

    def save(self, *args, **kwargs):
        self.code = (self.code or '').strip()
        if not self.code:
            self.code = _preserve_existing_value(self, 'code') or self.next_generated_code()
        super().save(*args, **kwargs)


class Employee(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Actif'
        ON_LEAVE = 'on_leave', 'En congé'
        SUSPENDED = 'suspended', 'Suspendu'
        TERMINATED = 'terminated', 'Sorti'

    matricule = models.CharField(max_length=30, unique=True, blank=True, verbose_name='Matricule')
    first_name = models.CharField(max_length=120, verbose_name='Prénom')
    last_name = models.CharField(max_length=120, verbose_name='Nom')
    email = models.EmailField(blank=True, verbose_name='Email')
    phone = models.CharField(max_length=30, blank=True, verbose_name='Téléphone')
    address = models.CharField(max_length=255, blank=True, verbose_name='Adresse')
    birth_date = models.DateField(null=True, blank=True, verbose_name='Date de naissance')
    hire_date = models.DateField(default=timezone.localdate, verbose_name="Date d'embauche")
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employees',
        verbose_name='Département',
    )
    job_title = models.CharField(max_length=150, verbose_name='Poste')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE, verbose_name='Statut')
    emergency_contact_name = models.CharField(max_length=150, blank=True, verbose_name="Contact d'urgence")
    emergency_contact_phone = models.CharField(max_length=30, blank=True, verbose_name="Téléphone d'urgence")
    notes = models.TextField(blank=True, verbose_name='Notes')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Mis à jour le')

    class Meta:
        verbose_name = 'Employé'
        verbose_name_plural = 'Employés'
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'{self.full_name} ({self.matricule})'

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'

    @classmethod
    def next_generated_matricule(cls):
        return _next_generated_value(cls, 'matricule', 'EMP-', width=4)

    def save(self, *args, **kwargs):
        self.matricule = (self.matricule or '').strip()
        if not self.matricule:
            self.matricule = _preserve_existing_value(self, 'matricule') or self.next_generated_matricule()
        super().save(*args, **kwargs)

    @property
    def active_contract(self):
        today = timezone.localdate()
        return self.contracts.filter(
            status=Contract.Status.ACTIVE,
        ).filter(
            models.Q(end_date__isnull=True) | models.Q(end_date__gte=today)
        ).order_by('-start_date').first()


class Contract(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Brouillon'
        ACTIVE = 'active', 'Actif'
        SUSPENDED = 'suspended', 'Suspendu'
        COMPLETED = 'completed', 'Terminé'
        TERMINATED = 'terminated', 'Rompu'

    class PayrollCycle(models.TextChoices):
        MONTHLY = 'monthly', 'Mensuel'
        BIWEEKLY = 'biweekly', 'Bimensuel'
        WEEKLY = 'weekly', 'Hebdomadaire'

    reference = models.CharField(max_length=40, blank=True, verbose_name='Référence')
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='contracts', verbose_name='Employé')
    contract_type = models.ForeignKey(ContractType, on_delete=models.PROTECT, related_name='contracts', verbose_name='Type de contrat')
    start_date = models.DateField(verbose_name='Date de début')
    end_date = models.DateField(null=True, blank=True, verbose_name='Date de fin')
    payroll_cycle = models.CharField(max_length=20, choices=PayrollCycle.choices, default=PayrollCycle.MONTHLY, verbose_name='Périodicité')
    base_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Salaire de base')
    housing_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Indemnité logement')
    transport_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Indemnité transport')
    other_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Autres indemnités')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE, verbose_name='Statut')
    notes = models.TextField(blank=True, verbose_name='Notes')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Mis à jour le')

    class Meta:
        verbose_name = 'Contrat'
        verbose_name_plural = 'Contrats'
        ordering = ['-start_date', 'employee__last_name']

    def __str__(self):
        label = self.reference or self.contract_type.name
        return f'{self.employee.full_name} - {label}'

    @classmethod
    def next_generated_reference(cls):
        return _next_generated_value(cls, 'reference', 'CTR-', width=4)

    def save(self, *args, **kwargs):
        self.reference = (self.reference or '').strip()
        if not self.reference:
            self.reference = _preserve_existing_value(self, 'reference') or self.next_generated_reference()
        super().save(*args, **kwargs)

    @property
    def total_monthly_compensation(self):
        return self.base_salary + self.housing_allowance + self.transport_allowance + self.other_allowance

    @property
    def is_current(self):
        today = timezone.localdate()
        if self.status != self.Status.ACTIVE:
            return False
        if self.end_date and self.end_date < today:
            return False
        return self.start_date <= today

    @property
    def duration_days(self):
        if not self.end_date:
            return None
        return (self.end_date - self.start_date).days + 1


class PayrollEntry(models.Model):
    class PaymentStatus(models.TextChoices):
        DRAFT = 'draft', 'Brouillon'
        VALIDATED = 'validated', 'Validé'
        PAID = 'paid', 'Payé'

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='payrolls', verbose_name='Employé')
    contract = models.ForeignKey(Contract, on_delete=models.SET_NULL, null=True, blank=True, related_name='payrolls', verbose_name='Contrat')
    year = models.PositiveIntegerField(verbose_name='Année')
    month = models.PositiveSmallIntegerField(verbose_name='Mois')
    gross_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Salaire brut')
    bonus = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Primes')
    overtime_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Heures supplémentaires')
    deduction_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Retenues')
    net_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'), verbose_name='Salaire net')
    payment_status = models.CharField(max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.DRAFT, verbose_name='Statut de paiement')
    payment_date = models.DateField(null=True, blank=True, verbose_name='Date de paiement')
    notes = models.TextField(blank=True, verbose_name='Notes')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Mis à jour le')

    class Meta:
        verbose_name = 'Paie'
        verbose_name_plural = 'Paies'
        ordering = ['-year', '-month', 'employee__last_name']
        unique_together = ('employee', 'year', 'month')

    def __str__(self):
        return f'{self.employee.full_name} - {self.period_label}'

    def save(self, *args, **kwargs):
        if not self.contract:
            self.contract = self.employee.active_contract
        if self.contract and self.gross_salary == Decimal('0.00'):
            self.gross_salary = self.contract.total_monthly_compensation
        self.net_salary = self.gross_salary + self.bonus + self.overtime_amount - self.deduction_amount
        super().save(*args, **kwargs)

    @property
    def period_label(self):
        return f'{self.month:02d}/{self.year}'

    @property
    def bulletin_reference(self):
        return f'BLT-{self.year}{self.month:02d}-{self.employee.matricule}'


class AttendanceRecord(models.Model):
    class Status(models.TextChoices):
        PRESENT = 'present', 'Présent'
        LATE = 'late', 'En retard'
        ABSENT = 'absent', 'Absent'
        HALF_DAY = 'half_day', 'Mi-temps'
        LEAVE = 'leave', 'En congé'
        REMOTE = 'remote', 'Télétravail'

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='attendances', verbose_name='Employé')
    date = models.DateField(default=timezone.localdate, verbose_name='Date')
    scheduled_start = models.TimeField(default=default_attendance_start_time, verbose_name='Début prévu')
    scheduled_end = models.TimeField(default=default_attendance_end_time, verbose_name='Fin prévue')
    check_in_time = models.TimeField(null=True, blank=True, verbose_name='Heure d’entrée')
    check_out_time = models.TimeField(null=True, blank=True, verbose_name='Heure de sortie')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PRESENT, verbose_name='Statut')
    worked_hours = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'), verbose_name='Heures travaillées')
    late_minutes = models.PositiveIntegerField(default=0, verbose_name='Retard (minutes)')
    notes = models.TextField(blank=True, verbose_name='Notes')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Mis à jour le')

    class Meta:
        verbose_name = 'Pointage'
        verbose_name_plural = 'Pointages'
        ordering = ['-date', 'employee__last_name']
        unique_together = ('employee', 'date')

    def __str__(self):
        return f'{self.employee.full_name} - {self.date:%d/%m/%Y}'

    def save(self, *args, **kwargs):
        if isinstance(self.date, str):
            self.date = parse_date(self.date)
        for field_name in ('scheduled_start', 'scheduled_end', 'check_in_time', 'check_out_time'):
            value = getattr(self, field_name)
            if isinstance(value, str):
                setattr(self, field_name, parse_time(value))

        self.late_minutes = 0
        self.worked_hours = Decimal('0.00')

        if self.check_in_time and self.scheduled_start:
            check_in_dt = datetime.combine(dt_date.today(), self.check_in_time)
            scheduled_start_dt = datetime.combine(dt_date.today(), self.scheduled_start)
            if check_in_dt > scheduled_start_dt:
                self.late_minutes = int((check_in_dt - scheduled_start_dt).total_seconds() // 60)
                if self.status == self.Status.PRESENT:
                    self.status = self.Status.LATE

        if self.check_in_time and self.check_out_time:
            check_in_dt = datetime.combine(dt_date.today(), self.check_in_time)
            check_out_dt = datetime.combine(dt_date.today(), self.check_out_time)
            if check_out_dt >= check_in_dt:
                duration_hours = Decimal(str((check_out_dt - check_in_dt).total_seconds() / 3600)).quantize(Decimal('0.01'))
                self.worked_hours = duration_hours

        super().save(*args, **kwargs)


class LeaveType(models.Model):
    code = models.CharField(max_length=20, unique=True, blank=True, verbose_name='Code')
    name = models.CharField(max_length=120, verbose_name='Nom')
    is_paid = models.BooleanField(default=True, verbose_name='Congé payé')
    annual_quota = models.PositiveIntegerField(null=True, blank=True, verbose_name='Quota annuel (jours)')
    description = models.TextField(blank=True, verbose_name='Description')

    class Meta:
        verbose_name = 'Type de congé'
        verbose_name_plural = 'Types de congé'
        ordering = ['name']

    def __str__(self):
        return self.name

    @classmethod
    def next_generated_code(cls):
        return _next_generated_value(cls, 'code', 'LVT-', width=3)

    def save(self, *args, **kwargs):
        self.code = (self.code or '').strip()
        if not self.code:
            self.code = _preserve_existing_value(self, 'code') or self.next_generated_code()
        super().save(*args, **kwargs)


class LeaveRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'En attente'
        APPROVED = 'approved', 'Approuvé'
        REJECTED = 'rejected', 'Rejeté'
        CANCELLED = 'cancelled', 'Annulé'

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='leave_requests', verbose_name='Employé')
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT, related_name='requests', verbose_name='Type de congé')
    start_date = models.DateField(verbose_name='Date de début')
    end_date = models.DateField(verbose_name='Date de fin')
    days_count = models.PositiveIntegerField(default=0, verbose_name='Nombre de jours')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, verbose_name='Statut')
    reason = models.TextField(blank=True, verbose_name='Motif')
    notes = models.TextField(blank=True, verbose_name='Notes')
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='grh_leave_approvals',
        verbose_name='Approuvé par',
    )
    approved_at = models.DateTimeField(null=True, blank=True, verbose_name='Approuvé le')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Créé le')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Mis à jour le')

    class Meta:
        verbose_name = 'Demande de congé'
        verbose_name_plural = 'Demandes de congé'
        ordering = ['-start_date', 'employee__last_name']

    def __str__(self):
        return f'{self.employee.full_name} - {self.leave_type.name}'

    def save(self, *args, **kwargs):
        if isinstance(self.start_date, str):
            self.start_date = parse_date(self.start_date)
        if isinstance(self.end_date, str):
            self.end_date = parse_date(self.end_date)
        if self.end_date >= self.start_date:
            self.days_count = (self.end_date - self.start_date).days + 1
        else:
            self.days_count = 0
        if self.status == self.Status.APPROVED and self.approved_at is None:
            self.approved_at = timezone.now()
        super().save(*args, **kwargs)
