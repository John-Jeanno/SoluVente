from django.contrib import admin
from django.db.models import Sum
from django.utils import timezone
from django.utils.html import format_html

from .models import (
	ApprovisionnementHuile,
	ProduitHuile,
	ReleveJournalierHuile,
	VenteHuile,
)


@admin.register(ProduitHuile)
class ProduitHuileAdmin(admin.ModelAdmin):
	list_display = ('nom_complet', 'type_huile_badge', 'viscosite', 'contenance_litres', 'stock_unites', 'prix_vente_unitaire', 'actif')
	list_filter = ('type_huile', 'actif', 'marque')
	search_fields = ('nom', 'marque', 'viscosite')
	change_list_template = 'admin/huile/produit_change_list.html'

	def nom_complet(self, obj):
		return f'{obj.marque} {obj.nom}'

	nom_complet.short_description = 'Produit'

	def type_huile_badge(self, obj):
		colors = {
			'MOTEUR': '#ef4444',
			'HYDRAULIQUE': '#0ea5e9',
			'TRANSMISSION': '#8b5cf6',
			'FREIN': '#f59e0b',
			'AUTRE': '#64748b',
		}
		return format_html(
			'<span style="background:{};color:#fff;padding:2px 10px;border-radius:12px;font-weight:700;font-size:0.8rem">{}</span>',
			colors.get(obj.type_huile, '#64748b'),
			obj.get_type_huile_display(),
		)

	type_huile_badge.short_description = 'Type'

	def changelist_view(self, request, extra_context=None):
		extra_context = extra_context or {}
		produits = ProduitHuile.objects.filter(actif=True)
		extra_context['stats'] = {
			'total_produits': produits.count(),
			'stock_unites': produits.aggregate(total=Sum('stock_unites'))['total'] or 0,
			'stock_litres': sum(item.stock_total_litres for item in produits),
			'en_alerte': sum(1 for item in produits if item.en_alerte),
		}
		return super().changelist_view(request, extra_context)


@admin.register(ApprovisionnementHuile)
class ApprovisionnementHuileAdmin(admin.ModelAdmin):
	list_display = ('reference', 'produit', 'date', 'quantite_unites', 'prix_achat_unitaire', 'montant_total', 'fournisseur', 'mode_reglement')
	list_filter = ('produit__type_huile', 'mode_reglement', 'date')
	search_fields = ('reference', 'produit__nom', 'produit__marque', 'fournisseur')
	readonly_fields = ('reference', 'montant_total', 'created_at')
	date_hierarchy = 'date'
	change_list_template = 'admin/huile/approvisionnement_change_list.html'
	fieldsets = (
		('Livraison', {'fields': ('reference', 'produit', 'date', 'fournisseur')}),
		('Quantités & Coût', {'fields': ('quantite_unites', 'prix_achat_unitaire', 'montant_total')}),
		('Règlement & Notes', {'fields': ('mode_reglement', 'notes', 'created_at')}),
	)

	def changelist_view(self, request, extra_context=None):
		extra_context = extra_context or {}
		queryset = self.get_queryset(request)
		extra_context['stats'] = {
			'total_appros': queryset.count(),
			'unites_total': queryset.aggregate(total=Sum('quantite_unites'))['total'] or 0,
			'montant_total': queryset.aggregate(total=Sum('montant_total'))['total'] or 0,
		}
		return super().changelist_view(request, extra_context)


@admin.register(VenteHuile)
class VenteHuileAdmin(admin.ModelAdmin):
	list_display = ('reference', 'produit', 'date', 'quantite_unites', 'prix_unitaire', 'montant_total', 'mode_paiement', 'vendeur')
	list_filter = ('produit__type_huile', 'mode_paiement', 'date')
	search_fields = ('reference', 'produit__nom', 'produit__marque', 'client_info', 'immatriculation', 'vendeur__firstname', 'vendeur__lastname')
	readonly_fields = ('reference', 'montant_total', 'created_at')
	date_hierarchy = 'date'
	change_list_template = 'admin/huile/vente_change_list.html'
	fieldsets = (
		('Transaction', {'fields': ('reference', 'produit', 'date', 'vendeur')}),
		('Détail', {'fields': ('quantite_unites', 'prix_unitaire', 'montant_total', 'mode_paiement')}),
		('Client', {'fields': ('client_info', 'immatriculation', 'notes', 'created_at')}),
	)

	def get_queryset(self, request):
		return super().get_queryset(request).select_related('produit', 'vendeur')

	def changelist_view(self, request, extra_context=None):
		extra_context = extra_context or {}
		queryset = self.get_queryset(request)
		today = timezone.localdate()
		ventes_today = VenteHuile.objects.filter(date__date=today)
		extra_context['stats'] = {
			'ventes_total': queryset.count(),
			'unites_total': queryset.aggregate(total=Sum('quantite_unites'))['total'] or 0,
			'montant_total': queryset.aggregate(total=Sum('montant_total'))['total'] or 0,
			'ventes_aujourdhui': ventes_today.count(),
		}
		return super().changelist_view(request, extra_context)


@admin.register(ReleveJournalierHuile)
class ReleveJournalierHuileAdmin(admin.ModelAdmin):
	list_display = ('produit', 'date', 'quantite_unites', 'litres_vendus', 'montant_total', 'statut_badge')
	list_filter = ('statut', 'produit__type_huile', 'date')
	search_fields = ('produit__nom', 'produit__marque')
	readonly_fields = ('quantite_unites', 'litres_vendus', 'montant_total')
	date_hierarchy = 'date'
	actions = ['cloturer_releves']
	change_list_template = 'admin/huile/releve_change_list.html'

	def statut_badge(self, obj):
		color = '#22c55e' if obj.statut == 'CLOTURE' else '#f59e0b'
		return format_html(
			'<span style="background:{};color:#fff;padding:2px 10px;border-radius:12px;font-weight:700;font-size:0.8rem">{}</span>',
			color,
			obj.get_statut_display(),
		)

	statut_badge.short_description = 'Statut'

	def changelist_view(self, request, extra_context=None):
		extra_context = extra_context or {}
		extra_context['produits'] = ProduitHuile.objects.filter(actif=True).order_by('marque', 'nom')
		extra_context['default_report_date'] = timezone.localdate().strftime('%Y-%m-%d')
		return super().changelist_view(request, extra_context)

	@admin.action(description='Clôturer les relevés sélectionnés')
	def cloturer_releves(self, request, queryset):
		count = 0
		for releve in queryset.filter(statut='OUVERT'):
			releve.cloture()
			count += 1
		self.message_user(request, f'{count} relevé(s) huile clôturé(s).')

# Register your models here.
