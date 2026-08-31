from django.contrib import admin
from django.contrib.admin.views.main import ChangeList
from django.db import models
from django.utils import timezone
import datetime
from django.utils.html import format_html
from django.urls import reverse

from .models import (Supplier, PurchaseOrder, PurchaseOrderLine, Reception, SupplierInvoice, ReorderRule, SupplierPayment)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone', 'address', 'payment_terms')
    list_filter = ('payment_terms',)
    search_fields = ('name', 'email', 'phone', 'address')
    fieldsets = (
        ('Informations du fournisseur', {
            'fields': ('name', 'email', 'phone', 'address', 'payment_terms')
        }),
    )


class PurchaseOrderLineInline(admin.TabularInline):
    model = PurchaseOrderLine
    extra = 1


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'supplier', 'date', 'status', 'print_link')
    list_filter = ('status', 'supplier', 'date')
    inlines = [PurchaseOrderLineInline]
    fieldsets = (
        ('Commande', {
            'fields': ('id', 'supplier', 'date', 'status')
        }),
    )
    readonly_fields = ('id', 'date')
    change_list_template = 'admin/achats/purchaseorder_change_list.html'
    
    def print_link(self, obj):
        """Ajoute un lien pour afficher et imprimer le bon de commande"""
        print_url = reverse('achats:purchase_order_print', args=[obj.pk])
        return format_html(
            '<a style="display:inline-block; padding:8px 16px; background-color:#0284c7; color:white; text-decoration:none; border-radius:4px; font-weight:bold;" href="{}" target="_blank">🖨️ Imprimer</a>',
            print_url
        )
    print_link.short_description = 'Actions'


@admin.register(Reception)
class ReceptionAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'date', 'print_link')
    list_filter = ('date',)
    change_list_template = 'admin/achats/reception_change_list.html'
    
    def print_link(self, obj):
        """Ajoute un lien pour afficher et imprimer le bon de réception"""
        print_url = reverse('achats:reception_print', args=[obj.pk])
        return format_html(
            '<a style="display:inline-block; padding:8px 16px; background-color:#10b981; color:white; text-decoration:none; border-radius:4px; font-weight:bold;" href="{}" target="_blank">🖨️ Imprimer</a>',
            print_url
        )
    print_link.short_description = 'Actions'


class SupplierInvoiceChangeList(ChangeList):
    def get_filters_params(self, params=None):
        params = super().get_filters_params(params)
        # Ne pas considérer ces paramètres comme des filtres admin classiques
        for p in ('start_date', 'end_date', 'e'):
            params.pop(p, None)
        return params


@admin.register(SupplierInvoice)
class SupplierInvoiceAdmin(admin.ModelAdmin):
    def get_changelist(self, request, **kwargs):
        return SupplierInvoiceChangeList

    list_display = ('number', 'supplier', 'date', 'amount_ttc', 'status', 'due_date', 'print_link')
    list_filter = ('supplier', 'date')
    search_fields = ('number', 'supplier__name')

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')

        def parse_date(value):
            if not value:
                return None
            for fmt in ('%Y-%m-%d', '%d/%m/%Y'):
                try:
                    return datetime.datetime.strptime(value, fmt).date()
                except ValueError:
                    continue
            return None

        start = parse_date(start_date)
        end = parse_date(end_date)

        if start:
            queryset = queryset.filter(date__gte=start)
        if end:
            queryset = queryset.filter(date__lte=end)

        return queryset

    def changelist_view(self, request, extra_context=None):
        response = super().changelist_view(request, extra_context)
        if hasattr(response, 'context_data') and response.context_data:
            cl = response.context_data.get('cl')
            if cl is not None:
                queryset = cl.get_queryset(request)
                total_amount = queryset.aggregate(total=models.Sum('amount_ttc'))['total'] or 0

                now = timezone.localtime()
                today = now.date()
                week_start = today - datetime.timedelta(days=today.weekday())
                month_start = today.replace(day=1)

                total_today = queryset.filter(date=today).aggregate(total=models.Sum('amount_ttc'))['total'] or 0
                total_week = queryset.filter(date__gte=week_start).aggregate(total=models.Sum('amount_ttc'))['total'] or 0
                total_month = queryset.filter(date__gte=month_start).aggregate(total=models.Sum('amount_ttc'))['total'] or 0

                response.context_data.update({
                    'total_amount': total_amount,
                    'total_today': total_today,
                    'total_week': total_week,
                    'total_month': total_month,
                    'start_date': request.GET.get('start_date', ''),
                    'end_date': request.GET.get('end_date', ''),
                    'all_suppliers': Supplier.objects.all().order_by('name'),
                    'current_supplier': request.GET.get('supplier__id__exact', ''),
                })
        return response
    readonly_fields = ('number', 'date', 'amount_vat', 'amount_ttc')
    fieldsets = (
        ('Informations générales', {
            'fields': ('number', 'supplier', 'date')
        }),
        ('Détails financiers', {
            'fields': ('amount_ht', 'vat_rate', 'amount_vat', 'amount_ttc', 'due_date', 'order', 'status')
        }),
    )
    change_list_template = 'admin/achats/supplierinvoice_change_list.html'
    
    def print_link(self, obj):
        """Ajoute un lien pour afficher et imprimer la facture fournisseur"""
        print_url = reverse('achats:supplier_invoice_print', args=[obj.pk])
        return format_html(
            '<a style="display:inline-block; padding:8px 16px; background-color:#f59e0b; color:white; text-decoration:none; border-radius:4px; font-weight:bold;" href="{}" target="_blank">🖨️ Imprimer</a>',
            print_url
        )
    print_link.short_description = 'Actions'


@admin.register(ReorderRule)
class ReorderRuleAdmin(admin.ModelAdmin):
    list_display = ('product', 'supplier', 'threshold', 'target')
    list_filter = ('supplier',)


@admin.register(SupplierPayment)
class SupplierPaymentAdmin(admin.ModelAdmin):
    """
    Enregistre les paiements fournisseurs et crée automatiquement
    les écritures comptables (Fournisseurs → Banque/Caisse)
    """
    list_display = (
        'id',
        'supplier_name',
        'invoice_number',
        'date',
        'invoice_date',
        'invoice_due_date',
        'invoice_status',
        'method',
        'amount',
        'reference',
    )
    list_filter = ('method', 'date')
    search_fields = ('supplier_invoice__supplier__name', 'supplier_invoice__number', 'reference')
    readonly_fields = ('date',)
    list_select_related = ('supplier_invoice__supplier',)
    change_list_template = 'admin/achats/supplierpayment_change_list.html'
    fieldsets = (
        ('Paiement fournisseur', {
            'fields': ('supplier_invoice', 'date', 'method', 'amount', 'reference')
        }),
    )
    
    def supplier_invoice(self, obj):
        return f"{obj.supplier_invoice.supplier.name} - {obj.supplier_invoice.number}"
    supplier_invoice.short_description = 'Facture fournisseur'

    def supplier_name(self, obj):
        return obj.supplier_invoice.supplier.name
    supplier_name.short_description = 'Fournisseur'
    supplier_name.admin_order_field = 'supplier_invoice__supplier__name'

    def invoice_number(self, obj):
        return obj.supplier_invoice.number
    invoice_number.short_description = 'N° facture'
    invoice_number.admin_order_field = 'supplier_invoice__number'

    def invoice_date(self, obj):
        return obj.supplier_invoice.date
    invoice_date.short_description = 'Date facture'
    invoice_date.admin_order_field = 'supplier_invoice__date'

    def invoice_due_date(self, obj):
        return obj.supplier_invoice.due_date
    invoice_due_date.short_description = 'Echéance'
    invoice_due_date.admin_order_field = 'supplier_invoice__due_date'

    def invoice_status(self, obj):
        return obj.supplier_invoice.get_status_display()
    invoice_status.short_description = 'Statut facture'
    invoice_status.admin_order_field = 'supplier_invoice__status'
