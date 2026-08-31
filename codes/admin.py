from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from .models import BarcodeEAN13, BarcodeLabel


@admin.register(BarcodeEAN13)
class BarcodeEAN13Admin(admin.ModelAdmin):
    list_display = ('ean13_code_display', 'product', 'generated_at', 'label_count', 'actions_display')
    search_fields = ('ean13_code', 'product__name')
    readonly_fields = ('generated_at',)
    list_filter = ('generated_at',)
    fieldsets = (
        ('Code-Barres', {
            'fields': ('ean13_code', 'product')
        }),
        ('Métadonnées', {
            'fields': ('generated_at',)
        }),
    )
    
    def formfield_for_dbfield(self, db_field, request, **kwargs):
        """Personnaliser l'affichage du champ ean13_code"""
        if db_field.name == 'ean13_code':
            kwargs['help_text'] = 'Laissez vide pour générer automatiquement un code EAN-13 unique'
            kwargs['required'] = False
        return super().formfield_for_dbfield(db_field, request, **kwargs)
    
    def ean13_code_display(self, obj):
        """Afficher le code-barres formaté"""
        return format_html(
            '<code style="letter-spacing: 2px; font-weight: bold;">{}</code>',
            obj.ean13_code
        )
    ean13_code_display.short_description = 'Code EAN-13'
    
    def label_count(self, obj):
        """Nombre d'étiquettes créées"""
        count = obj.labels.count()
        return format_html(
            '<span style="color: #667eea; font-weight: bold;">{} étiquette{}</span>',
            count,
            's' if count != 1 else ''
        )
    label_count.short_description = 'Étiquettes'
    
    def actions_display(self, obj):
        """Afficher les actions"""
        url = reverse('admin:codes_barcodeean13_change', args=[obj.id])
        return format_html(
            '<a class="button" href="{}#" style="background-color: #667eea;">Voir détails</a>',
            url
        )
    actions_display.short_description = 'Details'


@admin.register(BarcodeLabel)
class BarcodeLabelAdmin(admin.ModelAdmin):
    list_display = ('barcode_display', 'quantity_display', 'label_format', 'printed_status', 'created_at')
    list_filter = ('label_format', 'printed_at', 'created_at')
    search_fields = ('barcode__ean13_code',)
    readonly_fields = ('created_at', 'barcode_display')
    
    def barcode_display(self, obj):
        """Afficher le code-barres avec le produit"""
        return format_html(
            '<strong>{}</strong><br/><small>{}</small>',
            obj.barcode.ean13_code,
            obj.barcode.product.name
        )
    barcode_display.short_description = 'Code-Barres / Produit'
    
    def quantity_display(self, obj):
        """Afficher la quantité avec icône"""
        return format_html(
            '<span style="font-weight: bold; color: #667eea;">{}x</span>',
            obj.quantity
        )
    quantity_display.short_description = 'Quantité'
    
    def printed_status(self, obj):
        """Afficher le statut d'impression"""
        if obj.printed_at:
            return format_html(
                '<span style="color: green;">✓ {}</span>',
                obj.printed_at.strftime('%d/%m/%Y %H:%M')
            )
        else:
            return format_html('<span style="color: orange;">{}</span>', '⚠ Non imprimée')
    printed_status.short_description = 'Statut d\'impression'

