from django.contrib import admin
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from comptabilite.models import BankTransaction
from .models import CashFlow, BankReconciliation, TreasuryForecast


@admin.register(CashFlow)
class CashFlowAdmin(admin.ModelAdmin):
    list_display = ('date', 'type', 'amount', 'bank_account', 'reference', 'description')
    list_filter = ('type', 'bank_account', 'date')
    search_fields = ('description', 'reference')
    readonly_fields = ('created_at',)

    def get_changeform_initial_data(self, request):
        today = timezone.localdate()
        count = CashFlow.objects.filter(date=today).count() + 1
        return {'reference': f'CF-{today.strftime("%Y%m%d")}-{count:04d}'}

    fieldsets = (
        ('Mouvement de trésorerie', {
            'fields': ('type', 'amount', 'bank_account', 'date')
        }),
        ('Détails', {
            'fields': ('description', 'reference')
        }),
        ('Métadonnées', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )


@admin.register(BankReconciliation)
class BankReconciliationAdmin(admin.ModelAdmin):
    class BankReconciliationAdminForm(forms.ModelForm):
        class Meta:
            model = BankReconciliation
            fields = '__all__'

        def clean(self):
            cleaned_data = super().clean()
            bank_account = cleaned_data.get('bank_account')
            statement_date = cleaned_data.get('statement_date')
            transactions = cleaned_data.get('reconciled_transactions')

            if bank_account and statement_date and transactions:
                wrong_account = transactions.exclude(bank_account=bank_account)
                if wrong_account.exists():
                    raise ValidationError("Certaines opérations sélectionnées n'appartiennent pas au compte bancaire choisi.")

                future_transactions = transactions.filter(date__gt=statement_date)
                if future_transactions.exists():
                    raise ValidationError("Des opérations postérieures à la date du relevé ont été sélectionnées.")

            return cleaned_data

    form = BankReconciliationAdminForm
    list_display = (
        'statement_date',
        'bank_account',
        'statement_balance',
        'system_balance',
        'difference',
        'matched_transactions_count',
        'is_reconciled',
    )
    list_filter = ('is_reconciled', 'bank_account', 'statement_date')
    readonly_fields = ('system_balance', 'difference', 'created_at', 'reconciled_at')
    filter_horizontal = ('reconciled_transactions',)
    search_fields = ('bank_account__name', 'notes')
    actions = ('auto_reconcile_selected',)
    fields = ('bank_account', 'statement_date', 'statement_balance', 'system_balance', 'difference', 'reconciled_transactions', 'is_reconciled', 'notes', 'created_at', 'reconciled_at')

    def matched_transactions_count(self, obj):
        return obj.reconciled_transactions.count()
    matched_transactions_count.short_description = 'Ops rapprochées'

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        obj = form.instance

        # Auto-sélection intelligente si l'utilisateur n'a rien choisi.
        if obj.bank_account_id and obj.statement_date and not obj.reconciled_transactions.exists():
            auto_qs = BankTransaction.objects.filter(
                bank_account_id=obj.bank_account_id,
                date__lte=obj.statement_date,
                reconciled=False,
            ).order_by('date', 'id')
            if auto_qs.exists():
                obj.reconciled_transactions.set(auto_qs)
                note_line = f"Auto-sélection: {auto_qs.count()} opération(s) non rapprochée(s) jusqu'au {obj.statement_date}."
                obj.notes = f"{obj.notes}\n{note_line}" if obj.notes else note_line
                obj.save()

        if obj.is_reconciled:
            obj.reconciled_transactions.update(reconciled=True)

    @admin.action(description='Automatiser le rapprochement des éléments sélectionnés')
    def auto_reconcile_selected(self, request, queryset):
        reconciliations = 0
        transactions = 0

        for obj in queryset:
            if obj.bank_account_id and obj.statement_date and not obj.reconciled_transactions.exists():
                auto_qs = BankTransaction.objects.filter(
                    bank_account_id=obj.bank_account_id,
                    date__lte=obj.statement_date,
                    reconciled=False,
                ).order_by('date', 'id')
                if auto_qs.exists():
                    obj.reconciled_transactions.set(auto_qs)

            obj.is_reconciled = True
            obj.save()
            count = obj.reconciled_transactions.count()
            obj.reconciled_transactions.update(reconciled=True)

            reconciliations += 1
            transactions += count

        self.message_user(
            request,
            f"{reconciliations} rapprochement(s) automatisé(s), {transactions} opération(s) marquée(s) rapprochée(s).",
        )


@admin.register(TreasuryForecast)
class TreasuryForecastAdmin(admin.ModelAdmin):
    list_display = ('period_year', 'period_month', 'bank_account', 'projected_balance', 'confidence')
    list_filter = ('bank_account', 'confidence', 'period_year')
    readonly_fields = ('projected_balance', 'created_at', 'updated_at')
