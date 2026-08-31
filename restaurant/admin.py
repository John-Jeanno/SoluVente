from django.contrib import admin
from django.utils.html import format_html

from .models import (
    RestaurantCategory,
    RestaurantPayment,
    RestaurantProduct,
    RestaurantSale,
    RestaurantSaleItem,
    RestaurantTable,
)


class RestaurantSaleItemInline(admin.TabularInline):
    model = RestaurantSaleItem
    extra = 1


class RestaurantPaymentInline(admin.TabularInline):
    model = RestaurantPayment
    extra = 1
    fields = ('method', 'amount', 'phone_number', 'transaction_id')
    readonly_fields = ('transaction_id',)


@admin.register(RestaurantCategory)
class RestaurantCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'ordre', 'actif')
    list_editable = ('ordre', 'actif')
    search_fields = ('name',)
    ordering = ('ordre', 'name')


@admin.register(RestaurantProduct)
class RestaurantProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'actif', 'ordre', 'image_preview')
    list_editable = ('price', 'actif', 'ordre')
    list_filter = ('category', 'actif')
    search_fields = ('name', 'description', 'category__name')
    ordering = ('category__ordre', 'ordre', 'name')

    def image_preview(self, obj):
        if not obj.image:
            return '-'
        return format_html('<img src="{}" alt="{}" style="width:56px;height:56px;object-fit:cover;border-radius:10px;border:1px solid #d1d5db;" />', obj.image.url, obj.name)

    image_preview.short_description = 'Aperçu'


@admin.register(RestaurantTable)
class RestaurantTableAdmin(admin.ModelAdmin):
    list_display = ('name', 'seats', 'status', 'actif')
    list_filter = ('status', 'actif')
    list_editable = ('seats', 'status', 'actif')
    search_fields = ('name', 'notes')
    ordering = ('name',)


@admin.register(RestaurantSale)
class RestaurantSaleAdmin(admin.ModelAdmin):
    list_display = ('reference', 'date', 'table', 'vendeur', 'caisse_session', 'total', 'status')
    list_filter = ('status', 'date', 'table', 'vendeur', 'caisse_session')
    search_fields = ('reference', 'vendeur__firstname', 'vendeur__lastname', 'vendeur__username')
    readonly_fields = ('reference', 'date', 'total')
    ordering = ('-date', '-id')
    fieldsets = (
        ('Vente', {
            'fields': ('reference', 'vendeur', 'caisse_session', 'table', 'status', 'date')
        }),
        ('Total', {
            'fields': ('total',)
        }),
        ('Notes', {
            'fields': ('notes',)
        }),
    )

    def get_inlines(self, request, obj):
        if obj is None:
            return []
        return [RestaurantSaleItemInline, RestaurantPaymentInline]

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        form.instance.refresh_total()


@admin.register(RestaurantSaleItem)
class RestaurantSaleItemAdmin(admin.ModelAdmin):
    list_display = ('sale', 'product', 'quantity', 'price', 'total_price')
    list_filter = ('product__category',)
    search_fields = ('sale__reference', 'product__name')


@admin.register(RestaurantPayment)
class RestaurantPaymentAdmin(admin.ModelAdmin):
    list_display = ('sale', 'method', 'amount', 'transaction_id', 'date')
    list_filter = ('method', 'date')
    search_fields = ('sale__reference', 'phone_number', 'transaction_id')
    readonly_fields = ('transaction_id', 'date')

    def get_fields(self, request, obj=None):
        if obj is None:
            return ('sale', 'method', 'amount', 'phone_number')
        return ('sale', 'method', 'amount', 'phone_number', 'transaction_id', 'date')
