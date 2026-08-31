from decimal import Decimal

from django.contrib import admin
from django.utils.html import format_html

from .forms import ProductAdminForm
from .models import (Entrepot, Rayon, Category, Product, Lot, Stock, MouvementStock)

@admin.register(Entrepot)
class EntrepotAdmin(admin.ModelAdmin):
    change_list_template = 'admin/inventaire/entrepot_change_list.html'
    list_display = ('name', 'adresse')
    search_fields = ('name', 'adresse')
    fieldsets = (
        ('Informations de base', {
            'fields': ('name', 'adresse')
        }),
    )

@admin.register(Rayon)
class RayonAdmin(admin.ModelAdmin):
    change_list_template = 'admin/inventaire/rayon_change_list.html'
    list_display = ('name', 'entrepot')
    list_filter = ('entrepot',)
    search_fields = ('name',)
    fieldsets = (
        ('Rayon', {
            'fields': ('name', 'entrepot')
        }),
    )

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)
    change_list_template = 'admin/inventaire/category_change_list.html'

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductAdminForm
    list_display = ('name', 'category', 'purchase_price', 'sale_price', 'profit_display', 'stock_minimum')
    list_filter = ('category',)
    search_fields = ('name', 'barcode')
    fields = ('name', 'barcode', 'category', 'purchase_price', 'sale_price', 'profit_preview', 'stock_minimum')
    readonly_fields = ('profit_preview',)
    list_editable = ('purchase_price', 'sale_price', 'stock_minimum')
    # Configuration des templates spécialisés
    change_list_template = 'admin/inventaire/product_change_list.html'
    change_form_template = 'admin/inventaire/change_form.html'

    def profit_display(self, obj):
        if obj.unit_profit is None:
            return '-'
        color = '#047857' if obj.unit_profit >= 0 else '#b91c1c'
        formatted_profit = f'{obj.unit_profit:.2f}'
        return format_html('<strong style="color:{};">{}</strong>', color, formatted_profit)
    profit_display.short_description = 'Bénéfice'

    def profit_preview(self, obj):
        if obj and obj.unit_profit is not None:
            value = f'{obj.unit_profit:.2f} FCFA'
            help_text = 'Calcul actuel sur la fiche produit.'
            color = '#047857' if obj.unit_profit >= 0 else '#b91c1c'
        else:
            value = 'Renseignez les prix pour calculer le bénéfice'
            help_text = 'Le calcul se met à jour automatiquement pendant la saisie.'
            color = '#475569'
        return format_html(
            '<div id="profit-preview-box">'
            '<strong id="profit-preview-value" style="color:{};">{}</strong>'
            '<div id="profit-preview-help" style="margin-top:6px; color:#64748b;">{}</div>'
            '</div>',
            color,
            value,
            help_text,
        )
    profit_preview.short_description = 'Bénéfice calculé'

@admin.register(Lot)
class LotAdmin(admin.ModelAdmin):
    change_list_template = 'admin/inventaire/lot_change_list.html'
    list_display = (
        'get_product_name',
        'get_product_category',
        'get_product_barcode',
        'get_product_stock_minimum',
        'numero',
        'quantite',
        'date_expiration',
    )
    list_filter = ('product__category', 'product',)
    search_fields = ('numero', 'product__name', 'product__category__name', 'product__barcode')

    def get_product_name(self, obj):
        return obj.product.name
    get_product_name.admin_order_field = 'product__name'
    get_product_name.short_description = 'Nom du produit'

    def get_product_category(self, obj):
        return obj.product.category.name if obj.product.category else '-'
    get_product_category.admin_order_field = 'product__category__name'
    get_product_category.short_description = 'Catégorie'

    def get_product_barcode(self, obj):
        return obj.product.barcode or '-'
    get_product_barcode.admin_order_field = 'product__barcode'
    get_product_barcode.short_description = 'Code-barres'

    def get_product_stock_minimum(self, obj):
        return obj.product.stock_minimum
    get_product_stock_minimum.admin_order_field = 'product__stock_minimum'
    get_product_stock_minimum.short_description = 'Stock min'

@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    change_list_template = 'admin/inventaire/stock_change_list.html'
    list_display = (
        'product',
        'get_product_category',
        'get_product_barcode',
        'get_product_stock_minimum',
        'entrepot',
        'rayon',
        'quantite',
    )
    list_filter = ('entrepot', 'product__category', 'product')
    search_fields = ('product__name', 'product__category__name', 'product__barcode')
    change_form_template = 'admin/inventaire/stock_change_form.html'
    fieldsets = (
        ('Location', {
            'fields': ('product', 'entrepot', 'rayon')
        }),
        ('Quantité', {
            'fields': ('quantite',)
        }),
    )

    def get_product_category(self, obj):
        return obj.product.category.name if obj.product.category else '-'
    get_product_category.admin_order_field = 'product__category__name'
    get_product_category.short_description = 'Catégorie'

    def get_product_barcode(self, obj):
        return obj.product.barcode or '-'
    get_product_barcode.admin_order_field = 'product__barcode'
    get_product_barcode.short_description = 'Code-barres'

    def get_product_stock_minimum(self, obj):
        return obj.product.stock_minimum
    get_product_stock_minimum.admin_order_field = 'product__stock_minimum'
    get_product_stock_minimum.short_description = 'Stock min'

@admin.register(MouvementStock)
class MouvementStockAdmin(admin.ModelAdmin):
    change_list_template = 'admin/inventaire/mouvementstock_change_list.html'
    list_display = (
        'product',
        'get_product_category',
        'get_product_barcode',
        'get_product_price',
        'get_product_stock_minimum',
        'quantité',
        'type',
        'date',
        'source_entrepot',
        'destination_entrepot',
    )
    list_filter = ('product__category', 'product', 'type', 'date')
    search_fields = ('product__name', 'product__category__name', 'product__barcode')
    date_hierarchy = 'date'

    def get_product_category(self, obj):
        return obj.product.category.name if obj.product.category else '-'
    get_product_category.admin_order_field = 'product__category__name'
    get_product_category.short_description = 'Catégorie'

    def get_product_barcode(self, obj):
        return obj.product.barcode or '-'
    get_product_barcode.admin_order_field = 'product__barcode'
    get_product_barcode.short_description = 'Code-barres'

    def get_product_price(self, obj):
        return obj.product.sale_price if obj.product.sale_price is not None else obj.product.price
    get_product_price.admin_order_field = 'product__sale_price'
    get_product_price.short_description = 'Prix de vente'

    def get_product_stock_minimum(self, obj):
        return obj.product.stock_minimum
    get_product_stock_minimum.admin_order_field = 'product__stock_minimum'
    get_product_stock_minimum.short_description = 'Stock min'
