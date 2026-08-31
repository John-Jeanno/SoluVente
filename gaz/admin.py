from django.contrib import admin
from django.db.models import Sum
from django.utils import timezone
from django.utils.html import format_html

from .models import (
	ApprovisionnementGaz,
	FormatBouteilleGaz,
	ReleveJournalierGaz,
	VenteGaz,
)


@admin.register(FormatBouteilleGaz)
class FormatBouteilleGazAdmin(admin.ModelAdmin):
	list_display = ('nom', 'type_gaz_badge', 'capacite_kg', 'stock_plein', 'stock_vide', 'prix_recharge', 'prix_bouteille_pleine', 'actif')
	list_filter = ('type_gaz', 'actif')
	search_fields = ('nom',)
	change_list_template = 'admin/gaz/format_change_list.html'

	def type_gaz_badge(self, obj):
		color = '#f59e0b' if obj.type_gaz == 'BUTANE' else '#0ea5e9'
		return format_html(
			'<span style="background:{};color:#fff;padding:2px 10px;border-radius:12px;font-weight:700;font-size:0.8rem">{}</span>',
			color,
			obj.get_type_gaz_display(),
		)

	type_gaz_badge.short_description = 'Type'

	def changelist_view(self, request, extra_context=None):
		extra_context = extra_context or {}
		formats = FormatBouteilleGaz.objects.filter(actif=True)
		extra_context['stats'] = {
			'total_formats': formats.count(),
			'stock_plein': formats.aggregate(total=Sum('stock_plein'))['total'] or 0,
			'stock_vide': formats.aggregate(total=Sum('stock_vide'))['total'] or 0,
			'en_alerte': sum(1 for item in formats if item.en_alerte),
		}
		return super().changelist_view(request, extra_context)


@admin.register(ApprovisionnementGaz)
class ApprovisionnementGazAdmin(admin.ModelAdmin):
	list_display = ('reference', 'format_bouteille', 'date', 'quantite_bouteilles', 'cout_unitaire', 'montant_total', 'fournisseur', 'mode_reglement')
	list_filter = ('format_bouteille__type_gaz', 'mode_reglement', 'date')
	search_fields = ('reference', 'fournisseur', 'format_bouteille__nom')
	readonly_fields = ('reference', 'montant_total', 'created_at')
	date_hierarchy = 'date'
	change_list_template = 'admin/gaz/approvisionnement_change_list.html'
	fieldsets = (
		('Livraison', {'fields': ('reference', 'format_bouteille', 'date', 'fournisseur')}),
		('Quantités & Coût', {'fields': ('quantite_bouteilles', 'cout_unitaire', 'montant_total')}),
		('Règlement & Notes', {'fields': ('mode_reglement', 'notes', 'created_at')}),
	)

	def changelist_view(self, request, extra_context=None):
		extra_context = extra_context or {}
		queryset = self.get_queryset(request)
		extra_context['stats'] = {
			'total_appros': queryset.count(),
			'bouteilles_total': queryset.aggregate(total=Sum('quantite_bouteilles'))['total'] or 0,
			'montant_total': queryset.aggregate(total=Sum('montant_total'))['total'] or 0,
		}
		return super().changelist_view(request, extra_context)


@admin.register(VenteGaz)
class VenteGazAdmin(admin.ModelAdmin):
	list_display = ('reference', 'format_bouteille', 'type_operation', 'date', 'quantite_bouteilles', 'prix_unitaire', 'montant_total', 'mode_paiement', 'vendeur')
	list_filter = ('format_bouteille__type_gaz', 'type_operation', 'mode_paiement', 'date')
	search_fields = ('reference', 'client_info', 'telephone_client', 'format_bouteille__nom', 'vendeur__firstname', 'vendeur__lastname')
	readonly_fields = ('reference', 'montant_total', 'created_at')
	date_hierarchy = 'date'
	change_list_template = 'admin/gaz/vente_change_list.html'
	fieldsets = (
		('Transaction', {'fields': ('reference', 'format_bouteille', 'date', 'vendeur')}),
		('Détail', {'fields': ('type_operation', 'quantite_bouteilles', 'prix_unitaire', 'montant_total', 'mode_paiement')}),
		('Client', {'fields': ('client_info', 'telephone_client', 'notes', 'created_at')}),
	)

	def get_queryset(self, request):
		return super().get_queryset(request).select_related('format_bouteille', 'vendeur')

	def changelist_view(self, request, extra_context=None):
		extra_context = extra_context or {}
		queryset = self.get_queryset(request)
		today = timezone.localdate()
		ventes_today = VenteGaz.objects.filter(date__date=today)
		extra_context['stats'] = {
			'ventes_total': queryset.count(),
			'bouteilles_total': queryset.aggregate(total=Sum('quantite_bouteilles'))['total'] or 0,
			'montant_total': queryset.aggregate(total=Sum('montant_total'))['total'] or 0,
			'ventes_aujourdhui': ventes_today.count(),
		}
		return super().changelist_view(request, extra_context)


@admin.register(ReleveJournalierGaz)
class ReleveJournalierGazAdmin(admin.ModelAdmin):
	list_display = ('format_bouteille', 'date', 'quantite_bouteilles', 'montant_total', 'statut_badge')
	list_filter = ('statut', 'format_bouteille__type_gaz', 'date')
	search_fields = ('format_bouteille__nom',)
	readonly_fields = ('quantite_bouteilles', 'montant_total')
	date_hierarchy = 'date'
	actions = ['cloturer_releves']
	change_list_template = 'admin/gaz/releve_change_list.html'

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
		extra_context['formats'] = FormatBouteilleGaz.objects.filter(actif=True).order_by('nom')
		extra_context['default_report_date'] = timezone.localdate().strftime('%Y-%m-%d')
		return super().changelist_view(request, extra_context)

	@admin.action(description='Clôturer les relevés sélectionnés')
	def cloturer_releves(self, request, queryset):
		count = 0
		for releve in queryset.filter(statut='OUVERT'):
			releve.cloture()
			count += 1
		self.message_user(request, f'{count} relevé(s) gaz clôturé(s).')

# Register your models here.
