import datetime
from decimal import Decimal

from django.contrib import admin
from django.db.models import Sum, Count
from django.utils import timezone
from django.utils.html import format_html

from .models import Citerne, Pompe, PompeAffectation, Approvisionnement, VenteCarburant, ReleveJournalier


# ─── Inlines ─────────────────────────────────────────────────────────────────

class PompeInline(admin.TabularInline):
    model = Pompe
    extra = 1
    fields = ("nom", "index_compteur", "actif")


# ─── Citerne ─────────────────────────────────────────────────────────────────

@admin.register(Citerne)
class CiterneAdmin(admin.ModelAdmin):
    list_display = ("nom", "type_carburant_badge", "stock_barre", "capacite_litres", "seuil_alerte_litres", "actif")
    list_filter = ("type_carburant", "actif")
    search_fields = ("nom",)
    inlines = [PompeInline]
    change_list_template = "admin/carburant/citerne_change_list.html"

    def type_carburant_badge(self, obj):
        couleur = "#f97316" if obj.type_carburant == "SUPER" else "#22c55e"
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 10px;border-radius:12px;font-weight:bold;font-size:0.8rem">{}</span>',
            couleur, obj.get_type_carburant_display()
        )
    type_carburant_badge.short_description = "Type"

    def stock_barre(self, obj):
        pct = float(obj.taux_remplissage)
        couleur = "#22c55e" if pct > 30 else ("#f59e0b" if pct > 10 else "#ef4444")
        return format_html(
            '<div style="width:120px;background:#1e293b;border-radius:6px;overflow:hidden">'
            '<div style="width:{}%;background:{};height:18px;border-radius:6px;transition:all 0.3s"></div>'
            '</div><small style="color:#94a3b8">{} L ({}%)</small>',
            min(pct, 100), couleur, obj.stock_actuel_litres, pct
        )
    stock_barre.short_description = "Stock actuel"

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        citernes = Citerne.objects.filter(actif=True)
        extra_context["stats"] = {
            "total_citernes": citernes.count(),
            "en_alerte": sum(1 for c in citernes if c.en_alerte),
            "stock_super": citernes.filter(type_carburant="SUPER").aggregate(s=Sum("stock_actuel_litres"))["s"] or 0,
            "stock_diesel": citernes.filter(type_carburant="DIESEL").aggregate(s=Sum("stock_actuel_litres"))["s"] or 0,
        }
        return super().changelist_view(request, extra_context)


# ─── Pompe ────────────────────────────────────────────────────────────────────

@admin.register(Pompe)
class PompeAdmin(admin.ModelAdmin):
    list_display = ("nom", "citerne_nom", "type_carburant_display", "pompiste_actuel_display", "prise_service_display", "index_compteur_fmt", "actif")
    list_filter = ("citerne__type_carburant", "actif")
    search_fields = ("nom", "citerne__nom")
    change_list_template = "admin/carburant/pompe_change_list.html"

    def citerne_nom(self, obj):
        return obj.citerne.nom
    citerne_nom.short_description = "Citerne"
    citerne_nom.admin_order_field = "citerne__nom"

    def type_carburant_display(self, obj):
        return obj.citerne.get_type_carburant_display()
    type_carburant_display.short_description = "Carburant"

    def pompiste_actuel_display(self, obj):
        pompiste = obj.pompiste_actuel
        return pompiste.full_name if pompiste else "-"
    pompiste_actuel_display.short_description = "Pompiste actuel"

    def prise_service_display(self, obj):
        affectation = obj.affectation_active
        if not affectation:
            return "-"
        return timezone.localtime(affectation.start_time).strftime("%d/%m/%Y %H:%M")
    prise_service_display.short_description = "Début service"

    def index_compteur_fmt(self, obj):
        return f"{obj.index_compteur:,.3f}"
    index_compteur_fmt.short_description = "Index compteur actuel (L)"
    index_compteur_fmt.admin_order_field = "index_compteur"


# ─── Approvisionnement ───────────────────────────────────────────────────────

@admin.register(Approvisionnement)
class ApprovisionnementAdmin(admin.ModelAdmin):
    list_display = ("reference", "citerne", "date", "litres_livres", "prix_achat_litre", "montant_total_fmt", "fournisseur", "mode_reglement")
    list_filter = ("citerne__type_carburant", "mode_reglement", "date")
    search_fields = ("reference", "fournisseur", "citerne__nom")
    readonly_fields = ("reference", "montant_total", "created_at")
    date_hierarchy = "date"
    change_list_template = "admin/carburant/approvisionnement_change_list.html"

    fieldsets = (
        ("Livraison", {
            "fields": ("reference", "citerne", "date", "fournisseur")
        }),
        ("Quantités & Prix", {
            "fields": ("litres_livres", "prix_achat_litre", "montant_total")
        }),
        ("Règlement & Notes", {
            "fields": ("mode_reglement", "notes")
        }),
    )

    def montant_total_fmt(self, obj):
        return format_html("<strong>{}</strong>", f"{obj.montant_total:,.0f} FCFA")
    montant_total_fmt.short_description = "Montant total"

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        qs = self.get_queryset(request)
        today = timezone.localdate()
        extra_context["stats"] = {
            "total_livraisons": qs.count(),
            "litres_total": qs.aggregate(s=Sum("litres_livres"))["s"] or 0,
            "montant_total": qs.aggregate(s=Sum("montant_total"))["s"] or 0,
            "livraisons_mois": qs.filter(date__year=today.year, date__month=today.month).count(),
        }
        return super().changelist_view(request, extra_context)


# ─── VenteCarburant ──────────────────────────────────────────────────────────

@admin.register(VenteCarburant)
class VenteCarburantAdmin(admin.ModelAdmin):
    list_display = (
        "reference", "pompe_display", "type_carburant_display", "date",
        "litres_vendus", "prix_unitaire", "montant_total_fmt",
        "mode_paiement", "plaque_vehicule", "vendeur", "affectation_display"
    )
    list_filter = ("pompe__citerne__type_carburant", "mode_paiement", "pompe", "date")
    search_fields = ("reference", "plaque_vehicule", "client_info", "vendeur__firstname", "vendeur__lastname", "vendeur__username")
    readonly_fields = ("reference", "montant_total", "created_at")
    date_hierarchy = "date"
    change_list_template = "admin/carburant/vente_change_list.html"

    fieldsets = (
        ("Transaction", {
            "fields": ("reference", "pompe", "affectation", "date", "vendeur")
        }),
        ("Carburant & Prix", {
            "fields": ("litres_vendus", "prix_unitaire", "montant_total")
        }),
        ("Client & Véhicule", {
            "fields": ("plaque_vehicule", "client_info", "mode_paiement")
        }),
        ("Notes", {
            "fields": ("notes",)
        }),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request).select_related("pompe__citerne", "vendeur", "affectation__pompiste")
        start = request.GET.get("start_date")
        end = request.GET.get("end_date")
        for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                if start:
                    qs = qs.filter(date__gte=datetime.datetime.strptime(start, fmt))
                    break
            except ValueError:
                continue
        for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                if end:
                    qs = qs.filter(date__lte=datetime.datetime.combine(
                        datetime.datetime.strptime(end, fmt).date(), datetime.time.max
                    ))
                    break
            except ValueError:
                continue
        return qs

    def pompe_display(self, obj):
        return obj.pompe.nom
    pompe_display.short_description = "Pompe"
    pompe_display.admin_order_field = "pompe__nom"

    def type_carburant_display(self, obj):
        couleur = "#f97316" if obj.pompe.citerne.type_carburant == "SUPER" else "#22c55e"
        return format_html(
            '<span style="color:{};font-weight:600">{}</span>',
            couleur, obj.pompe.citerne.get_type_carburant_display()
        )
    type_carburant_display.short_description = "Type"

    def montant_total_fmt(self, obj):
        return format_html("<strong>{}</strong>", f"{obj.montant_total:,.0f} FCFA")
    montant_total_fmt.short_description = "Montant"

    def affectation_display(self, obj):
        if not obj.affectation_id:
            return "-"
        return format_html(
            "{}<br><small style='color:#64748b'>{}</small>",
            obj.affectation.pompiste.full_name,
            timezone.localtime(obj.affectation.start_time).strftime("%d/%m/%Y %H:%M"),
        )
    affectation_display.short_description = "Pompiste affecté"

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        qs = self.get_queryset(request)
        today = timezone.localdate()
        ventes_jour = VenteCarburant.objects.filter(date__date=today)
        extra_context["stats"] = {
            "ventes_total": qs.count(),
            "litres_total": qs.aggregate(s=Sum("litres_vendus"))["s"] or 0,
            "montant_total": qs.aggregate(s=Sum("montant_total"))["s"] or 0,
            "ventes_aujourd_hui": ventes_jour.count(),
            "litres_aujourd_hui": ventes_jour.aggregate(s=Sum("litres_vendus"))["s"] or 0,
            "montant_aujourd_hui": ventes_jour.aggregate(s=Sum("montant_total"))["s"] or 0,
        }
        return super().changelist_view(request, extra_context)


@admin.register(PompeAffectation)
class PompeAffectationAdmin(admin.ModelAdmin):
    list_display = (
        "pompe", "pompiste", "start_time", "end_time", "duration_hours_display",
        "ventes_display", "montant_display", "statut_display"
    )
    list_filter = ("pompe__citerne__type_carburant", "pompiste", "start_time")
    search_fields = ("pompe__nom", "pompiste__firstname", "pompiste__lastname", "pompiste__username")
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "start_time"

    def duration_hours_display(self, obj):
        return f"{obj.duration_hours:.2f} h"
    duration_hours_display.short_description = "Durée"

    def ventes_display(self, obj):
        return obj.sales_summary()["nb_ventes"]
    ventes_display.short_description = "Ventes"

    def montant_display(self, obj):
        return f"{obj.sales_summary()['total_montant']:,.0f} FCFA"
    montant_display.short_description = "Montant"

    def statut_display(self, obj):
        color = "#22c55e" if obj.is_active else "#64748b"
        label = "Active" if obj.is_active else "Terminée"
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 10px;border-radius:12px;font-weight:600;font-size:0.8rem">{}</span>',
            color,
            label,
        )
    statut_display.short_description = "Statut"


# ─── ReleveJournalier ────────────────────────────────────────────────────────

@admin.register(ReleveJournalier)
class ReleveJournalierAdmin(admin.ModelAdmin):
    list_display = ("pompe", "date", "index_debut", "index_fin", "litres_vendus", "montant_total_fmt", "statut_badge")
    list_filter = ("statut", "pompe__citerne__type_carburant", "date")
    search_fields = ("pompe__nom",)
    readonly_fields = ("litres_vendus", "montant_total")
    date_hierarchy = "date"
    actions = ["cloture_releves"]
    change_list_template = "admin/carburant/releve_change_list.html"

    def statut_badge(self, obj):
        couleur = "#22c55e" if obj.statut == "CLOTURE" else "#f59e0b"
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 10px;border-radius:12px;font-weight:600;font-size:0.8rem">{}</span>',
            couleur, obj.get_statut_display()
        )
    statut_badge.short_description = "Statut"

    def montant_total_fmt(self, obj):
        return f"{obj.montant_total:,.0f} FCFA"
    montant_total_fmt.short_description = "Montant"

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context["pompes"] = Pompe.objects.filter(actif=True).select_related("citerne").order_by("nom")
        extra_context["default_report_date"] = timezone.localdate().strftime("%Y-%m-%d")
        return super().changelist_view(request, extra_context)

    @admin.action(description="✅ Clôturer les relevés sélectionnés")
    def cloture_releves(self, request, queryset):
        count = 0
        for releve in queryset.filter(statut="OUVERT"):
            releve.cloture()
            count += 1
        self.message_user(request, f"{count} relevé(s) clôturé(s) avec succès.")
