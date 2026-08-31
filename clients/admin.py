from django.contrib import admin
from django.utils.html import format_html

from .models import Customer, Coupon, LoyaltyCard, TierDiscount, Newsletter


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone', 'tier', 'points')
    search_fields = ('name', 'email', 'phone')
    list_filter = ('tier',)
    fieldsets = (
        ('Informations personnelles', {
            'fields': ('name', 'email', 'phone')
        }),
        ('Fidélité', {
            'fields': ('tier', 'points')
        }),
    )
    # Configuration des templates spécialisés
    change_list_template = 'admin/clients/change_list.html'
    change_form_template = 'admin/clients/change_form.html'


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_percent', 'valid_from', 'valid_to', 'active')
    list_filter = ('active',)
    search_fields = ('code',)


@admin.register(LoyaltyCard)
class LoyaltyCardAdmin(admin.ModelAdmin):
    list_display = (
        'card_number',
        'customer_name',
        'customer_email',
        'customer_phone',
        'qr_code_display',
        'created_at',
    )
    search_fields = ('card_number', 'customer__name', 'customer__email', 'customer__phone')
    readonly_fields = ('card_number', 'qr_code', 'created_at')
    change_list_template = 'admin/clients/loyaltycard_change_list.html'

    def customer_name(self, obj):
        return obj.customer.name
    customer_name.short_description = "Nom complet"

    def customer_email(self, obj):
        return obj.customer.email
    customer_email.short_description = "Email"

    def customer_phone(self, obj):
        return obj.customer.phone
    customer_phone.short_description = "Téléphone"

    def qr_code_display(self, obj):
        if obj.qr_code:
            return format_html('<a href="{}" target="_blank">{}</a>', obj.qr_code, obj.qr_code)
        return '-'
    qr_code_display.short_description = "Code QR"


@admin.register(TierDiscount)
class TierDiscountAdmin(admin.ModelAdmin):
    list_display = ('tier', 'discount_percent')


@admin.register(Newsletter)
class NewsletterAdmin(admin.ModelAdmin):
    list_display = ('name', 'segment_tier', 'sent_at', 'created_at')
    list_filter = ('segment_tier', 'sent_at')
    search_fields = ('name', 'subject')
    filter_horizontal = ('recipients',)
