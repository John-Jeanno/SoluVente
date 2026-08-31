from django.contrib import admin
from django.db.models import Avg, Count, Sum

from .models import (
    CategorieVehicule,
    Laveur,
    LavageVehicule,
    ProprietaireVehicule,
    TarifLavage,
    Vehicule,
)


@admin.register(Laveur)
class LaveurAdmin(admin.ModelAdmin):
    change_list_template = 'admin/laverie/laveur_change_list.html'
    list_display = ('nom_complet', 'telephone', 'email', 'actif', 'nombre_lavages')
    list_filter = ('actif',)
    search_fields = ('nom_complet', 'telephone', 'email')

    def nombre_lavages(self, obj):
        return obj.lavages.count()

    nombre_lavages.short_description = 'Lavages'


@admin.register(ProprietaireVehicule)
class ProprietaireVehiculeAdmin(admin.ModelAdmin):
    change_list_template = 'admin/laverie/proprietairevehicule_change_list.html'
    list_display = ('nom_complet', 'telephone', 'email', 'nombre_vehicules')
    search_fields = ('nom_complet', 'telephone', 'email')

    def nombre_vehicules(self, obj):
        return obj.vehicules.count()

    nombre_vehicules.short_description = 'Véhicules'


@admin.register(CategorieVehicule)
class CategorieVehiculeAdmin(admin.ModelAdmin):
    change_list_template = 'admin/laverie/categorievehicule_change_list.html'
    list_display = ('nom', 'actif', 'nombre_tarifs')
    list_filter = ('actif',)
    search_fields = ('nom',)

    def nombre_tarifs(self, obj):
        return obj.tarifs.count()

    nombre_tarifs.short_description = 'Tarifs'


@admin.register(Vehicule)
class VehiculeAdmin(admin.ModelAdmin):
    change_list_template = 'admin/laverie/vehicule_change_list.html'
    list_display = ('immatriculation', 'marque', 'modele', 'categorie', 'proprietaire', 'actif')
    list_filter = ('categorie', 'actif')
    search_fields = ('immatriculation', 'marque', 'modele', 'proprietaire__nom_complet', 'proprietaire__telephone')
    autocomplete_fields = ('proprietaire', 'categorie')


@admin.register(TarifLavage)
class TarifLavageAdmin(admin.ModelAdmin):
    change_list_template = 'admin/laverie/tariflavage_change_list.html'
    list_display = ('categorie', 'type_service', 'prix', 'duree_estimee_minutes', 'actif')
    list_filter = ('type_service', 'actif', 'categorie')
    search_fields = ('categorie__nom',)


@admin.register(LavageVehicule)
class LavageVehiculeAdmin(admin.ModelAdmin):
    change_list_template = 'admin/laverie/lavagevehicule_change_list.html'
    list_display = (
        'reference',
        'vehicule',
        'proprietaire',
        'laveur',
        'type_service',
        'prix_applique',
        'date_reception',
        'statut',
        'mode_paiement',
    )
    list_filter = ('statut', 'mode_paiement', 'laveur', 'tarif__type_service', 'vehicule__categorie', 'date_reception')
    search_fields = (
        'reference',
        'vehicule__immatriculation',
        'vehicule__marque',
        'vehicule__modele',
        'vehicule__proprietaire__nom_complet',
        'laveur__nom_complet',
    )
    autocomplete_fields = ('vehicule', 'tarif', 'laveur')
    readonly_fields = ('reference', 'created_at')
    date_hierarchy = 'date_reception'
    fieldsets = (
        ('Lavage', {
            'fields': ('reference', 'vehicule', 'tarif', 'laveur', 'prix_applique')
        }),
        ('Suivi', {
            'fields': ('date_reception', 'date_fin', 'statut', 'mode_paiement')
        }),
        ('Compléments', {
            'fields': ('observations', 'created_at')
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('vehicule__proprietaire', 'tarif', 'laveur')

    def proprietaire(self, obj):
        return obj.vehicule.proprietaire.nom_complet

    proprietaire.short_description = 'Propriétaire'
    proprietaire.admin_order_field = 'vehicule__proprietaire__nom_complet'

    def type_service(self, obj):
        return obj.tarif.get_type_service_display()

    type_service.short_description = 'Service'
    type_service.admin_order_field = 'tarif__type_service'

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        queryset = self.get_queryset(request)
        extra_context['stats'] = {
            'total_lavages': queryset.count(),
            'chiffre_affaires': queryset.aggregate(total=Sum('prix_applique'))['total'] or 0,
            'panier_moyen': queryset.aggregate(avg=Avg('prix_applique'))['avg'] or 0,
            'vehicules_uniques': queryset.values('vehicule_id').distinct().count(),
            'termines': queryset.filter(statut__in=['TERMINE', 'LIVRE']).count(),
            'par_service': queryset.values('tarif__type_service').annotate(total=Count('id')).order_by('-total')[:4],
        }
        return super().changelist_view(request, extra_context)