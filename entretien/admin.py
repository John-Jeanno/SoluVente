from django.contrib import admin

from .models import (
    AffectationEntretien,
    BonSortieAtelier,
    EntretienVehicule,
    PieceConsommee,
    Technicien,
    TypeEntretien,
)


class PieceConsommeeInline(admin.TabularInline):
    model = PieceConsommee
    extra = 0
    autocomplete_fields = ('produit', 'fournisseur')


class AffectationEntretienInline(admin.TabularInline):
    model = AffectationEntretien
    extra = 0
    autocomplete_fields = ('technicien',)


@admin.action(description='Valider les bons de sortie sélectionnés')
def valider_bons_sortie(modeladmin, request, queryset):
    for bon_sortie in queryset:
        bon_sortie.valider()


@admin.register(Technicien)
class TechnicienAdmin(admin.ModelAdmin):
    list_display = ('nom_complet', 'specialite', 'telephone', 'email', 'actif', 'nombre_affectations')
    list_filter = ('actif', 'specialite')
    search_fields = ('nom_complet', 'specialite', 'telephone', 'email')

    def nombre_affectations(self, obj):
        return obj.affectations.count()

    nombre_affectations.short_description = 'Affectations'


@admin.register(TypeEntretien)
class TypeEntretienAdmin(admin.ModelAdmin):
    list_display = ('nom', 'categorie', 'duree_estimee_heures', 'cout_base', 'actif')
    list_filter = ('categorie', 'actif')
    search_fields = ('nom', 'description')


@admin.register(EntretienVehicule)
class EntretienVehiculeAdmin(admin.ModelAdmin):
    list_display = (
        'reference',
        'vehicule',
        'type_entretien',
        'techniciens_affectes_display',
        'priorite',
        'statut',
        'total_cout_display',
        'date_reception',
        'date_fin',
    )
    list_filter = ('statut', 'priorite', 'type_entretien__categorie', 'date_reception')
    search_fields = (
        'reference',
        'vehicule__immatriculation',
        'vehicule__marque',
        'vehicule__modele',
        'vehicule__proprietaire__nom_complet',
        'type_entretien__nom',
    )
    autocomplete_fields = ('vehicule', 'type_entretien')
    readonly_fields = (
        'reference',
        'created_at',
        'total_cout_display',
        'total_cout_pieces_display',
        'techniciens_affectes_display',
    )
    date_hierarchy = 'date_reception'
    inlines = (AffectationEntretienInline, PieceConsommeeInline)
    fieldsets = (
        ('Ordre d\'entretien', {
            'fields': ('reference', 'vehicule', 'type_entretien', 'priorite', 'statut')
        }),
        ('Planification', {
            'fields': ('date_reception', 'date_prevue', 'date_debut', 'date_fin', 'kilometrage')
        }),
        ('Intervention', {
            'fields': ('description_panne', 'travaux_effectues', 'techniciens_affectes_display')
        }),
        ('Coûts', {
            'fields': ('cout_main_oeuvre', 'cout_pieces', 'total_cout_pieces_display', 'total_cout_display')
        }),
        ('Compléments', {
            'fields': ('observations', 'created_at')
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'vehicule__proprietaire',
            'type_entretien',
        ).prefetch_related('affectations__technicien')

    def techniciens_affectes_display(self, obj):
        return obj.techniciens_affectes or 'Non affecté'

    techniciens_affectes_display.short_description = 'Techniciens'

    def total_cout_display(self, obj):
        return f'{obj.total_cout:.2f} FCFA'

    total_cout_display.short_description = 'Coût total'

    def total_cout_pieces_display(self, obj):
        return f'{obj.total_cout_pieces:.2f} FCFA'

    total_cout_pieces_display.short_description = 'Pièces totales'


@admin.register(AffectationEntretien)
class AffectationEntretienAdmin(admin.ModelAdmin):
    list_display = ('entretien', 'technicien', 'role', 'start_time', 'end_time', 'duration_hours_display')
    list_filter = ('role', 'technicien', 'start_time')
    search_fields = ('entretien__reference', 'entretien__vehicule__immatriculation', 'technicien__nom_complet')
    autocomplete_fields = ('entretien', 'technicien')
    readonly_fields = ('created_at', 'updated_at', 'duration_hours_display')
    date_hierarchy = 'start_time'
    fieldsets = (
        ('Affectation', {
            'fields': ('entretien', 'technicien', 'role')
        }),
        ('Période', {
            'fields': ('start_time', 'end_time', 'duration_hours_display')
        }),
        ('Notes', {
            'fields': ('notes', 'created_at', 'updated_at')
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('entretien__vehicule', 'technicien')

    def duration_hours_display(self, obj):
        return f'{obj.duration_hours:.2f} h'

    duration_hours_display.short_description = 'Durée'


@admin.register(PieceConsommee)
class PieceConsommeeAdmin(admin.ModelAdmin):
    list_display = ('entretien', 'produit', 'fournisseur', 'bon_sortie', 'quantite', 'prix_unitaire', 'montant_total_display', 'created_at')
    list_filter = ('fournisseur', 'produit__category', 'created_at')
    search_fields = ('entretien__reference', 'produit__name', 'fournisseur__name', 'bon_sortie__reference')
    autocomplete_fields = ('entretien', 'bon_sortie', 'produit', 'fournisseur')
    readonly_fields = ('created_at', 'montant_total_display')

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('entretien', 'produit', 'fournisseur', 'bon_sortie')

    def montant_total_display(self, obj):
        return f'{obj.montant_total:.2f} FCFA'

    montant_total_display.short_description = 'Montant total'


@admin.register(BonSortieAtelier)
class BonSortieAtelierAdmin(admin.ModelAdmin):
    list_display = ('reference', 'entretien', 'fournisseur', 'entrepot_source', 'statut', 'total_quantite', 'montant_total_display', 'date_sortie')
    list_filter = ('statut', 'entrepot_source', 'fournisseur', 'date_sortie')
    search_fields = ('reference', 'entretien__reference', 'entretien__vehicule__immatriculation', 'fournisseur__name')
    autocomplete_fields = ('entretien', 'fournisseur', 'entrepot_source')
    readonly_fields = ('reference', 'created_at', 'montant_total_display', 'total_quantite')
    actions = (valider_bons_sortie,)
    inlines = (PieceConsommeeInline,)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('entretien__vehicule', 'fournisseur', 'entrepot_source').prefetch_related('lignes__produit')

    def montant_total_display(self, obj):
        return f'{obj.montant_total:.2f} FCFA'

    montant_total_display.short_description = 'Montant total'
