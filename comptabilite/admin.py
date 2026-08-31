from django.contrib import admin

from .models import (Account, Journal, Entry, BankAccount, BankTransaction, TaxRate, TaxDeclaration)


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    change_list_template = 'admin/comptabilite/entry/change_list.html'
    list_display = ('code', 'name', 'type', 'solde')
    search_fields = ('code', 'name')

    def solde(self, obj):
        return obj.solde
    solde.short_description = 'Solde'


@admin.register(Journal)
class JournalAdmin(admin.ModelAdmin):
    change_list_template = 'admin/comptabilite/entry/change_list.html'
    list_display = ('code', 'name')
    search_fields = ('code', 'name')


@admin.register(Entry)
class EntryAdmin(admin.ModelAdmin):
    list_display = ('date', 'reference', 'journal', 'account', 'label', 'debit', 'credit')
    list_filter = ('journal',)
    search_fields = ('reference', 'label')
    # Template spécifique uniquement pour les écritures
    change_list_template = 'admin/comptabilite/entry/change_list.html'


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    change_list_template = 'admin/comptabilite/entry/change_list.html'
    list_display = ('numero', 'name', 'type', 'solde')
    search_fields = ('name', 'bank_name', 'iban')
    fieldsets = (
        ('Compte Bancaire', {
            'fields': ('name', 'bank_name', 'iban')
        }),
    )

    def numero(self, obj):
        return obj.iban or f"ID {obj.id}"
    numero.short_description = 'Numéro'

    def type(self, obj):
        return obj.bank_name
    type.short_description = 'Type'

    def solde(self, obj):
        return obj.solde
    solde.short_description = 'Solde'


@admin.register(BankTransaction)
class BankTransactionAdmin(admin.ModelAdmin):
    # Utilise le template commun entry/change_list.html qui gère account, journal et banktransaction
    change_list_template = 'admin/comptabilite/entry/change_list.html'
    list_display = ('bank_account', 'date', 'description', 'amount', 'reconciled')
    list_filter = ('reconciled', 'bank_account')
    search_fields = ('description', 'bank_account__name')
    date_hierarchy = 'date'
    ordering = ('-date',)

    fieldsets = (
        ('Informations générales', {
            'fields': ('bank_account', 'date', 'description')
        }),
        ('Détails financiers', {
            'fields': ('amount', 'reconciled')
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('bank_account')


@admin.register(TaxRate)
class TaxRateAdmin(admin.ModelAdmin):
    change_list_template = 'admin/comptabilite/entry/change_list.html'
    list_display = ('name', 'rate')


@admin.register(TaxDeclaration)
class TaxDeclarationAdmin(admin.ModelAdmin):
    change_list_template = 'admin/comptabilite/entry/change_list.html'
    list_display = ('period_start', 'period_end', 'total_sales', 'total_tax')
