from django.contrib import admin
from django.contrib.auth.hashers import identify_hasher
from django.db.models import Sum
from .models import Vendeur, CaisseSession, VentesVendeur


@admin.register(Vendeur)
class VendeurAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'username', 'email', 'commission_percent', 'statut', 'date_embauche')
    list_filter = ('statut', 'date_embauche')
    search_fields = ('firstname', 'lastname', 'email', 'username')
    fieldsets = (
        ('Informations de Base', {
            'fields': ('firstname', 'lastname', 'email', 'phone')
        }),
        ('Accès POS', {
            'fields': ('username', 'password_hash'),
            'description': 'Identifiants uniques pour l\'accès au POS'
        }),
        ('Informations Professionnelles', {
            'fields': ('date_embauche', 'statut', 'commission_percent')
        }),
        ('Lien', {
            'fields': ('user',),
            'classes': ('collapse',)
        }),
    )
    readonly_fields = ('created_at', 'updated_at')

    def save_model(self, request, obj, form, change):
        old_password = None
        if change and obj.pk:
            old_password = Vendeur.objects.filter(pk=obj.pk).values_list('password_hash', flat=True).first()

        # Si la valeur a changé et n'est pas déjà un hash Django, on la hache.
        if obj.password_hash and obj.password_hash != old_password:
            try:
                identify_hasher(obj.password_hash)
            except Exception:
                obj.set_password(obj.password_hash)

        super().save_model(request, obj, form, change)


@admin.register(CaisseSession)
class CaisseSessionAdmin(admin.ModelAdmin):
    change_list_template = 'admin/vendeurs/caissesession_change_list.html'
    list_display = (
        'vendeur_full_name',
        'vendeur_email',
        'vendeur_username',
        'vendeur_date_embauche',
        'timestamp_ouverture',
        'montant_ouverture',
        'statut',
        'montant_clôture',
    )
    list_filter = ('statut', 'timestamp_ouverture')
    search_fields = ('vendeur__firstname', 'vendeur__lastname', 'vendeur__email', 'vendeur__username')
    readonly_fields = ('timestamp_ouverture', 'timestamp_clôture')
    fieldsets = (
        ('Vendeur', {
            'fields': ('vendeur',)
        }),
        ('Ouverture', {
            'fields': ('montant_ouverture', 'timestamp_ouverture', 'notes_ouverture')
        }),
        ('Clôture', {
            'fields': ('montant_clôture', 'timestamp_clôture', 'notes_clôture', 'statut')
        }),
    )

    def vendeur_full_name(self, obj):
        return obj.vendeur.full_name
    vendeur_full_name.short_description = 'Nom complet'
    vendeur_full_name.admin_order_field = 'vendeur__lastname'

    def vendeur_email(self, obj):
        return obj.vendeur.email
    vendeur_email.short_description = 'Email'
    vendeur_email.admin_order_field = 'vendeur__email'

    def vendeur_username(self, obj):
        return obj.vendeur.username
    vendeur_username.short_description = 'Username'
    vendeur_username.admin_order_field = 'vendeur__username'

    def vendeur_date_embauche(self, obj):
        return obj.vendeur.date_embauche
    vendeur_date_embauche.short_description = 'Embauche'
    vendeur_date_embauche.admin_order_field = 'vendeur__date_embauche'


@admin.register(VentesVendeur)
class VentesVendeurAdmin(admin.ModelAdmin):
    change_list_template = 'admin/vendeurs/ventesvendeur/change_list.html'
    list_display = ('vendeur', 'date', 'montant', 'nombre_articles', 'moyen_paiement')
    list_filter = ('moyen_paiement', 'date', 'vendeur')
    search_fields = ('vendeur__firstname', 'vendeur__lastname')
    fieldsets = (
        ('Vendeur', {
            'fields': ('vendeur', 'caisse_session')
        }),
        ('Détails de la Vente', {
            'fields': ('date', 'montant', 'nombre_articles', 'moyen_paiement')
        }),
    )
    readonly_fields = ('date',)

    def changelist_view(self, request, extra_context=None):
        response = super().changelist_view(request, extra_context=extra_context)

        if not hasattr(response, 'context_data') or not response.context_data:
            return response

        cl = response.context_data.get('cl')
        if cl is None:
            return response

        filtered_queryset = cl.queryset
        totals_by_vendor = filtered_queryset.values(
            'vendeur__firstname',
            'vendeur__lastname',
        ).annotate(
            total_montant=Sum('montant'),
        ).order_by('-total_montant', 'vendeur__lastname', 'vendeur__firstname')

        response.context_data['totaux_par_vendeur'] = totals_by_vendor
        response.context_data['total_global_vendeurs'] = filtered_queryset.aggregate(
            total=Sum('montant')
        )['total'] or 0
        return response
