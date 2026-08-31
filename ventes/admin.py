from django.contrib import admin
from django.contrib.admin.views.main import ChangeList
from django.db.models import Sum
from django.utils import timezone
import datetime
from .models import (Sale, SaleItem, Payment, RealInvoice, CreditNote, Invoice)


def parse_admin_date(value):
    if not value:
        return None
    for fmt in ('%Y-%m-%d', '%d/%m/%Y'):
        try:
            return datetime.datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def apply_date_range_filter(queryset, request, date_lookup):
    start = parse_admin_date(request.GET.get('start_date'))
    end = parse_admin_date(request.GET.get('end_date'))
    quick_period = request.GET.get('quick_period')

    if not start and not end and quick_period:
        today = timezone.localdate()

        if quick_period == 'today':
            start = end = today
        elif quick_period == 'week':
            start = today - datetime.timedelta(days=today.weekday())
            end = today
        elif quick_period == 'month':
            start = today.replace(day=1)
            end = today
        elif quick_period == 'year':
            start = today.replace(month=1, day=1)
            end = today

    if start:
        queryset = queryset.filter(**{f'{date_lookup}__date__gte': start})
    if end:
        queryset = queryset.filter(**{f'{date_lookup}__date__lte': end})

    return queryset

class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 1

class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 1


class TopSellingProductListFilter(admin.SimpleListFilter):
    title = 'Produit le plus vendu'
    parameter_name = 'top_product'

    def lookups(self, request, model_admin):
        ranked_products = apply_date_range_filter(
            SaleItem.objects.select_related('product'),
            request,
            'sale__date',
        ).values('product_id', 'product__name').annotate(
            total_quantity=Sum('quantity')
        ).order_by('-total_quantity', 'product__name')[:20]

        return [
            (str(item['product_id']), f"{item['product__name']} ({item['total_quantity']})")
            for item in ranked_products
            if item['product_id'] and item['product__name']
        ]

    def queryset(self, request, queryset):
        if not self.value():
            return queryset

        if queryset.model is SaleItem:
            return queryset.filter(product_id=self.value())

        return queryset.filter(saleitem__product_id=self.value()).distinct()


class DateRangeChangeList(ChangeList):
    def get_filters_params(self, params=None):
        params = super().get_filters_params(params)
        for parameter in ('start_date', 'end_date', 'quick_period', 'e'):
            params.pop(parameter, None)
        return params


class DateRangeFilterAdminMixin:
    date_range_lookup = None

    def get_changelist(self, request, **kwargs):
        return DateRangeChangeList

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if not self.date_range_lookup:
            return queryset
        return apply_date_range_filter(queryset, request, self.date_range_lookup)

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context.update({
            'start_date': request.GET.get('start_date', ''),
            'end_date': request.GET.get('end_date', ''),
            'quick_period': request.GET.get('quick_period', ''),
        })
        return super().changelist_view(request, extra_context)

@admin.register(Sale)
class SaleAdmin(DateRangeFilterAdminMixin, admin.ModelAdmin):
    date_range_lookup = 'date'
    list_display = ('id', 'customer', 'date', 'total', 'status')
    inlines = [SaleItemInline, PaymentInline]
    list_filter = ('status', 'date')
    readonly_fields = ('id', 'date', 'total')
    fieldsets = (
        ('Vente', {
            'fields': ('id', 'customer', 'date', 'status')
        }),
        ('Total', {
            'fields': ('total',)
        }),
    )
    # Configuration des templates spécialisés
    change_list_template = 'admin/ventes/change_list.html'
    change_form_template = 'admin/ventes/change_form.html'

@admin.register(SaleItem)
class SaleItemAdmin(DateRangeFilterAdminMixin, admin.ModelAdmin):
    date_range_lookup = 'sale__date'
    change_list_template = 'admin/ventes/saleitem_change_list.html'
    list_display = (
        'id',
        'sale_reference',
        'sale_date',
        'customer_name',
        'vendeur_name',
        'product_name',
        'product_barcode',
        'product_category',
        'quantity',
        'price',
        'line_total',
    )
    list_select_related = ('sale__customer', 'sale__vendeur', 'product__category')
    search_fields = (
        'sale__id',
        'sale__customer__name',
        'sale__vendeur__firstname',
        'sale__vendeur__lastname',
        'product__name',
        'product__barcode',
    )
    list_filter = ('sale__status', 'sale__vendeur', TopSellingProductListFilter, 'product__category')
    ordering = ('-sale__date', '-id')

    def get_queryset(self, request):
        queryset = super().get_queryset(request).select_related(
            'sale__customer', 'sale__vendeur', 'product__category'
        )
        return queryset

    def sale_reference(self, obj):
        return f"Vente #{obj.sale_id}"
    sale_reference.short_description = 'Vente'
    sale_reference.admin_order_field = 'sale__id'

    def sale_date(self, obj):
        return obj.sale.date
    sale_date.short_description = 'Date vente'
    sale_date.admin_order_field = 'sale__date'

    def customer_name(self, obj):
        if obj.sale.customer:
            return obj.sale.customer.name
        return 'Comptant'
    customer_name.short_description = 'Client'
    customer_name.admin_order_field = 'sale__customer__name'

    def vendeur_name(self, obj):
        if obj.sale.vendeur:
            return obj.sale.vendeur.full_name
        return '-'
    vendeur_name.short_description = 'Vendeur'
    vendeur_name.admin_order_field = 'sale__vendeur__lastname'

    def product_name(self, obj):
        return obj.product.name
    product_name.short_description = 'Produit'
    product_name.admin_order_field = 'product__name'

    def product_barcode(self, obj):
        return obj.product.barcode or '-'
    product_barcode.short_description = 'Code-barres'
    product_barcode.admin_order_field = 'product__barcode'

    def product_category(self, obj):
        return obj.product.category.name
    product_category.short_description = 'Catégorie'
    product_category.admin_order_field = 'product__category__name'

    def line_total(self, obj):
        return obj.total_price
    line_total.short_description = 'Total ligne'

    def changelist_view(self, request, extra_context=None):
        from vendeurs.models import Vendeur

        current_vendeur = request.GET.get('sale__vendeur__id__exact', '')

        # Listes pour les selects
        all_vendeurs = Vendeur.objects.all().order_by('lastname', 'firstname')

        extra_context = extra_context or {}
        extra_context.update({
            'all_vendeurs': all_vendeurs,
            'current_vendeur': current_vendeur,
        })

        return super().changelist_view(request, extra_context)

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('sale', 'method', 'amount')
    list_filter = ('method',)
    change_list_template = 'admin/ventes/payment_change_list.html'

@admin.register(Invoice)
class InvoiceAdmin(DateRangeFilterAdminMixin, admin.ModelAdmin):
    date_range_lookup = 'date'
    def get_changelist(self, request, **kwargs):
        return DateRangeChangeList

    # Utiliser le modèle Sale pour afficher l'historique des ventes
    model = Sale
    queryset = Sale.objects.all()

    list_display = ('id', 'customer', 'vendeur', 'total', 'date', 'status')
    list_filter = ('customer', 'vendeur', TopSellingProductListFilter, 'date', 'status')
    search_fields = ('customer__name', 'vendeur__firstname', 'vendeur__lastname', 'saleitem__product__name')
    ordering = ('-date',)
    date_hierarchy = 'date'  # Filtre par date hiérarchique

    # Utiliser le template personnalisé pour les ventes
    change_list_template = 'admin/ventes/change_list.html'

    def get_queryset(self, request):
        return apply_date_range_filter(Sale.objects.all(), request, 'date')

    def changelist_view(self, request, extra_context=None):
        response = super().changelist_view(request, extra_context)

        cl = None
        if hasattr(response, 'context_data') and response.context_data:
            cl = response.context_data.get('cl')

        if cl is not None:
            queryset = cl.get_queryset(request)
            total_sales = queryset.aggregate(total=Sum('total'))['total'] or 0

            now = timezone.localtime()
            today = now.date()
            week_start = today - datetime.timedelta(days=today.weekday())
            month_start = today.replace(day=1)

            total_today = queryset.filter(date__date=today).aggregate(total=Sum('total'))['total'] or 0
            total_week = queryset.filter(date__date__gte=week_start).aggregate(total=Sum('total'))['total'] or 0
            total_month = queryset.filter(date__date__gte=month_start).aggregate(total=Sum('total'))['total'] or 0

            response.context_data.update({
                'total_sales': total_sales,
                'total_today': total_today,
                'total_week': total_week,
                'total_month': total_month,
                'start_date': request.GET.get('start_date', ''),
                'end_date': request.GET.get('end_date', ''),
                'quick_period': request.GET.get('quick_period', ''),
            })

        return response

    def has_add_permission(self, request):
        return False  # Pas d'ajout depuis cette vue

    def has_change_permission(self, request, obj=None):
        return False  # Pas de modification

    def has_delete_permission(self, request, obj=None):
        return False  # Pas de suppression


@admin.register(RealInvoice)
class RealInvoiceAdmin(admin.ModelAdmin):
    list_display = ('number', 'sale', 'get_vendeur', 'get_status', 'date')
    readonly_fields = ('number', 'date')
    fieldsets = (
        ('Facture', {
            'fields': ('number', 'date', 'sale'),
        }),
    )

    def get_vendeur(self, obj):
        if obj.sale and obj.sale.vendeur:
            return obj.sale.vendeur.full_name
        return '-'
    get_vendeur.admin_order_field = 'sale__vendeur__lastname'
    get_vendeur.short_description = 'Vendeur'

    def get_status(self, obj):
        if obj.sale:
            status_colors = {
                'OUVERTE': '🟡 OUVERTE',
                'PAYEE': '🟢 PAYÉE',
                'FERMEE': '⚫ FERMÉE',
                'ANNULEE': '🔴 ANNULÉE',
            }
            return status_colors.get(obj.sale.status, obj.sale.status)
        return '-'
    get_status.admin_order_field = 'sale__status'
    get_status.short_description = 'Statut'

@admin.register(CreditNote)
class CreditNoteAdmin(admin.ModelAdmin):
    list_display = ('number', 'sale', 'date', 'amount')
    readonly_fields = ('number', 'date')
    change_list_template = 'admin/ventes/creditnote_change_list.html'
    fieldsets = (
        ('Avoir', {
            'fields': ('number', 'date', 'sale', 'amount'),
        }),
    )
