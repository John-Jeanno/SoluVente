from decimal import Decimal, InvalidOperation
import datetime

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from vendeurs.models import Vendeur

from .models import Approvisionnement, Citerne, ModeReglement, Pompe, PompeAffectation, ReleveJournalier, TypeCarburant, VenteCarburant


def _parse_datetime_input(value, default=None):
    if not value:
        return default or timezone.now()
    parsed = parse_datetime(value)
    if parsed is None:
        try:
            parsed = datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M")
        except ValueError as exc:
            raise ValueError("Date/heure invalide.") from exc
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def _parse_date_input(value, default):
    if not value:
        return default
    try:
        return datetime.datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return default


def _parse_int_input(value):
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _attach_active_assignments(pompes):
    pompe_list = list(pompes)
    affectations = {
        affectation.pompe_id: affectation
        for affectation in PompeAffectation.objects.filter(
            pompe__in=pompe_list,
            end_time__isnull=True,
        ).select_related("pompiste", "pompe__citerne")
    }
    for pompe in pompe_list:
        pompe.active_assignment = affectations.get(pompe.pk)
    return pompe_list


def _sales_for_pompiste(queryset, pompiste):
    return queryset.filter(
        Q(affectation__pompiste=pompiste) | Q(affectation__isnull=True, vendeur=pompiste)
    )


# ─────────────────────────────────────────────────────────────────────────────
# Dashboard
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    today = timezone.localdate()
    message = None
    message_type = "success"

    if request.method == "POST":
        action = request.POST.get("action")
        try:
            if action == "setup_initiale":
                if Citerne.objects.exists() or Pompe.objects.exists():
                    raise ValueError("La configuration initiale existe déjà.")

                super_capacity = Decimal(request.POST.get("super_capacity", "0").replace(",", "."))
                super_stock = Decimal(request.POST.get("super_stock", "0").replace(",", "."))
                diesel_capacity = Decimal(request.POST.get("diesel_capacity", "0").replace(",", "."))
                diesel_stock = Decimal(request.POST.get("diesel_stock", "0").replace(",", "."))

                if super_capacity <= 0 or diesel_capacity <= 0:
                    raise ValueError("Les capacités doivent être positives.")
                if super_stock < 0 or diesel_stock < 0:
                    raise ValueError("Les stocks initiaux doivent être positifs.")
                if super_stock > super_capacity or diesel_stock > diesel_capacity:
                    raise ValueError("Le stock initial ne peut pas dépasser la capacité.")

                with transaction.atomic():
                    citerne_super = Citerne.objects.create(
                        nom=request.POST.get("super_name", "Citerne Super").strip() or "Citerne Super",
                        type_carburant=TypeCarburant.SUPER,
                        capacite_litres=super_capacity,
                        stock_actuel_litres=super_stock,
                        seuil_alerte_litres=max(Decimal("300"), super_capacity * Decimal("0.10")),
                        actif=True,
                    )
                    citerne_diesel = Citerne.objects.create(
                        nom=request.POST.get("diesel_name", "Citerne Diesel").strip() or "Citerne Diesel",
                        type_carburant=TypeCarburant.DIESEL,
                        capacite_litres=diesel_capacity,
                        stock_actuel_litres=diesel_stock,
                        seuil_alerte_litres=max(Decimal("300"), diesel_capacity * Decimal("0.10")),
                        actif=True,
                    )
                    Pompe.objects.create(
                        nom=request.POST.get("super_pump", "Pompe 1").strip() or "Pompe 1",
                        citerne=citerne_super,
                        actif=True,
                    )
                    Pompe.objects.create(
                        nom=request.POST.get("diesel_pump", "Pompe 2").strip() or "Pompe 2",
                        citerne=citerne_diesel,
                        actif=True,
                    )

                message = "✅ Configuration initiale créée avec succès. Vous pouvez commencer les approvisionnements et les ventes."

            elif action == "assigner_pompiste":
                pompe = get_object_or_404(Pompe, pk=int(request.POST.get("pompe_id", 0)), actif=True)
                pompiste = get_object_or_404(Vendeur, pk=int(request.POST.get("pompiste_id", 0)), statut="actif")
                start_time = _parse_datetime_input(request.POST.get("start_time"), timezone.now())
                notes = request.POST.get("assignment_notes", "").strip()
                PompeAffectation.objects.create(
                    pompe=pompe,
                    pompiste=pompiste,
                    start_time=start_time,
                    notes=notes,
                )
                message = f"✅ {pompiste.full_name} est maintenant affecté à {pompe.nom}."

            elif action == "cloturer_affectation":
                affectation = get_object_or_404(PompeAffectation, pk=int(request.POST.get("affectation_id", 0)))
                affectation.end_time = _parse_datetime_input(request.POST.get("end_time"), timezone.now())
                if request.POST.get("close_notes", "").strip():
                    affectation.notes = (affectation.notes + "\n" + request.POST.get("close_notes", "").strip()).strip()
                affectation.save()
                message = f"✅ Affectation clôturée pour {affectation.pompe.nom}."
        except (ValidationError, ValueError, InvalidOperation, PompeAffectation.DoesNotExist) as exc:
            message = f"❌ Erreur : {exc}"
            message_type = "danger"

    citernes = Citerne.objects.filter(actif=True).prefetch_related("pompes")
    pompes = _attach_active_assignments(Pompe.objects.filter(actif=True).select_related("citerne").order_by("nom"))
    ventes_jour = VenteCarburant.objects.filter(date__date=today)
    appros_mois = Approvisionnement.objects.filter(
        date__year=today.year, date__month=today.month
    )
    affectations_actives = PompeAffectation.objects.filter(end_time__isnull=True).select_related("pompe__citerne", "pompiste").order_by("pompe__nom")
    affectations_recentes = PompeAffectation.objects.select_related("pompe__citerne", "pompiste").order_by("-start_time")[:10]
    affectations_actives_rows = [
        {
            "affectation": affectation,
            "summary": affectation.sales_summary(),
        }
        for affectation in affectations_actives
    ]

    stats = {
        "litres_vendus_jour": ventes_jour.aggregate(s=Sum("litres_vendus"))["s"] or Decimal("0"),
        "montant_jour": ventes_jour.aggregate(s=Sum("montant_total"))["s"] or Decimal("0"),
        "nb_ventes_jour": ventes_jour.count(),
        "litres_appro_mois": appros_mois.aggregate(s=Sum("litres_livres"))["s"] or Decimal("0"),
        "montant_appro_mois": appros_mois.aggregate(s=Sum("montant_total"))["s"] or Decimal("0"),
        "pompes_affectees": affectations_actives.count(),
        "pompes_sans_pompiste": max(len(pompes) - affectations_actives.count(), 0),
    }

    dernières_ventes = VenteCarburant.objects.select_related(
        "pompe__citerne", "vendeur", "affectation__pompiste"
    ).order_by("-date")[:10]

    return render(request, "carburant/dashboard.html", {
        "citernes": citernes,
        "pompes": pompes,
        "stats": stats,
        "dernières_ventes": dernières_ventes,
        "today": today,
        "message": message,
        "message_type": message_type,
        "setup_required": not citernes.exists() or not pompes,
        "pompistes": Vendeur.objects.filter(statut="actif").order_by("firstname", "lastname"),
        "affectations_actives_rows": affectations_actives_rows,
        "affectations_recentes": affectations_recentes,
        "current_datetime": timezone.localtime(),
    })


# ─────────────────────────────────────────────────────────────────────────────
# POS (Point de Vente Carburant)
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def pos(request):
    pompes = _attach_active_assignments(Pompe.objects.filter(actif=True).select_related("citerne").order_by("nom"))
    modes = ModeReglement.choices
    message = None
    message_type = "success"

    if not pompes:
        return render(request, "carburant/pos.html", {
            "pompes": pompes,
            "modes": modes,
            "message": "⚠️ Aucune pompe active n'est configurée. Commencez par initialiser la station.",
            "message_type": "danger",
            "setup_required": True,
        })

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "vente":
            try:
                pompe_id = int(request.POST.get("pompe_id", 0))
                litres = Decimal(request.POST.get("litres", "0").replace(",", "."))
                prix = Decimal(request.POST.get("prix_unitaire", "0").replace(",", "."))
                mode = request.POST.get("mode_paiement", ModeReglement.ESPECES)
                plaque = request.POST.get("plaque_vehicule", "").strip()
                client = request.POST.get("client_info", "").strip()
                notes = request.POST.get("notes", "").strip()

                if litres <= 0 or prix <= 0:
                    raise ValueError("Litres et prix doivent être positifs.")

                pompe = get_object_or_404(Pompe, pk=pompe_id, actif=True)

                # Vérifier stock suffisant
                if pompe.citerne.stock_actuel_litres < litres:
                    raise ValueError(
                        f"Stock insuffisant. Disponible : {pompe.citerne.stock_actuel_litres} L"
                    )

                # Récupérer vendeur de session si disponible
                vendeur = None
                vendeur_id = request.session.get("vendeur_id")
                if vendeur_id:
                    try:
                        vendeur = Vendeur.objects.get(pk=vendeur_id)
                    except Exception:
                        pass

                affectation_active = pompe.affectation_active
                if affectation_active and vendeur and affectation_active.pompiste_id != vendeur.id:
                    raise ValueError(
                        f"{pompe.nom} est actuellement affectée à {affectation_active.pompiste.full_name}."
                    )

                VenteCarburant.objects.create(
                    pompe=pompe,
                    affectation=affectation_active,
                    litres_vendus=litres,
                    prix_unitaire=prix,
                    mode_paiement=mode,
                    plaque_vehicule=plaque,
                    client_info=client,
                    vendeur=vendeur or (affectation_active.pompiste if affectation_active else None),
                    notes=notes,
                )
                message = f"✅ Vente enregistrée : {litres} L — {litres * prix:,.0f} FCFA"

            except (ValueError, InvalidOperation) as exc:
                message = f"❌ Erreur : {exc}"
                message_type = "danger"

    return render(request, "carburant/pos.html", {
        "pompes": pompes,
        "modes": modes,
        "message": message,
        "message_type": message_type,
        "setup_required": False,
    })


# ─────────────────────────────────────────────────────────────────────────────
# Approvisionnements
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def approvisionnements(request):
    citernes = Citerne.objects.filter(actif=True)
    modes = ModeReglement.choices
    message = None
    message_type = "success"

    if not citernes.exists():
        return render(request, "carburant/approvisionnements.html", {
            "citernes": citernes,
            "modes": modes,
            "liste": [],
            "message": "⚠️ Aucune citerne active n'est configurée. Commencez par initialiser la station.",
            "message_type": "danger",
            "setup_required": True,
        })

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "appro":
            try:
                citerne_id = int(request.POST.get("citerne_id", 0))
                litres = Decimal(request.POST.get("litres_livres", "0").replace(",", "."))
                prix = Decimal(request.POST.get("prix_achat_litre", "0").replace(",", "."))
                fournisseur = request.POST.get("fournisseur", "").strip()
                mode = request.POST.get("mode_reglement", ModeReglement.ESPECES)
                notes = request.POST.get("notes", "").strip()

                if litres <= 0 or prix <= 0:
                    raise ValueError("Litres et prix doivent être positifs.")
                if not fournisseur:
                    raise ValueError("Le fournisseur est obligatoire.")

                citerne = get_object_or_404(Citerne, pk=citerne_id, actif=True)

                # Vérifier que le stock ne dépasse pas la capacité
                if citerne.stock_actuel_litres + litres > citerne.capacite_litres:
                    raise ValueError(
                        f"Dépassement de capacité. Espace libre : {citerne.capacite_litres - citerne.stock_actuel_litres} L"
                    )

                Approvisionnement.objects.create(
                    citerne=citerne,
                    litres_livres=litres,
                    prix_achat_litre=prix,
                    fournisseur=fournisseur,
                    mode_reglement=mode,
                    notes=notes,
                )
                message = f"✅ Approvisionnement enregistré : {litres} L de {citerne.get_type_carburant_display()}"

            except (ValueError, InvalidOperation) as exc:
                message = f"❌ Erreur : {exc}"
                message_type = "danger"

    liste = Approvisionnement.objects.select_related("citerne").order_by("-date")[:50]
    return render(request, "carburant/approvisionnements.html", {
        "citernes": citernes,
        "modes": modes,
        "liste": liste,
        "message": message,
        "message_type": message_type,
        "setup_required": False,
    })


# ─────────────────────────────────────────────────────────────────────────────
# API JSON — prix courant par pompe (pour le POS)
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def api_pompe_info(request, pompe_id):
    pompe = get_object_or_404(Pompe, pk=pompe_id, actif=True)
    # Prix par défaut = dernier approvisionnement de la citerne
    dernier_appro = (
        Approvisionnement.objects.filter(citerne=pompe.citerne)
        .order_by("-date")
        .first()
    )
    # Prix de vente courant : on part du dernier appro ou on renvoie 0
    prix_achat = dernier_appro.prix_achat_litre if dernier_appro else Decimal("0")
    affectation_active = pompe.affectation_active
    return JsonResponse({
        "pompe_nom": pompe.nom,
        "type_carburant": pompe.citerne.get_type_carburant_display(),
        "stock_litres": float(pompe.citerne.stock_actuel_litres),
        "prix_achat_litre": float(prix_achat),
        "pompiste_actuel": affectation_active.pompiste.full_name if affectation_active else None,
        "service_demarre": timezone.localtime(affectation_active.start_time).isoformat() if affectation_active else None,
    })


# ─────────────────────────────────────────────────────────────────────────────
# Rapport journalier imprimable
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def rapport_journalier_pompe_print(request):
    pompes = Pompe.objects.filter(actif=True).select_related("citerne").order_by("nom")
    selected_pompe = None
    selected_date = timezone.localdate()

    date_str = request.GET.get("date")
    if date_str:
        try:
            selected_date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            pass

    pompe_id = request.GET.get("pompe")
    if pompe_id:
        try:
            selected_pompe = pompes.get(pk=int(pompe_id))
        except (Pompe.DoesNotExist, ValueError):
            selected_pompe = None
    elif pompes.exists():
        selected_pompe = pompes.first()

    ventes = VenteCarburant.objects.none()
    total_litres = Decimal("0")
    total_montant = Decimal("0")
    releve = None

    if selected_pompe:
        ventes = VenteCarburant.objects.filter(
            pompe=selected_pompe,
            date__date=selected_date,
        ).select_related("vendeur", "affectation__pompiste").order_by("date")

        agg = ventes.aggregate(
            total_litres=Sum("litres_vendus"),
            total_montant=Sum("montant_total"),
        )
        total_litres = agg["total_litres"] or Decimal("0")
        total_montant = agg["total_montant"] or Decimal("0")
        releve = ReleveJournalier.objects.filter(
            pompe=selected_pompe,
            date=selected_date,
        ).first()

    affectations_jour = PompeAffectation.objects.none()
    if selected_pompe:
        affectations_jour = PompeAffectation.objects.filter(
            pompe=selected_pompe,
            start_time__date__lte=selected_date,
        ).filter(
            Q(end_time__isnull=True) | Q(end_time__date__gte=selected_date)
        ).select_related("pompiste").order_by("start_time")

    return render(request, "carburant/rapport_journalier_print.html", {
        "pompes": pompes,
        "selected_pompe": selected_pompe,
        "selected_date": selected_date,
        "ventes": ventes,
        "total_litres": total_litres,
        "total_montant": total_montant,
        "releve": releve,
        "affectations_jour": affectations_jour,
    })


@login_required
def rapport_pompistes(request):
    today = timezone.localdate()
    period_start = _parse_date_input(request.GET.get("start_date"), today.replace(day=1))
    period_end = _parse_date_input(request.GET.get("end_date"), today)
    if period_end < period_start:
        period_start, period_end = period_end, period_start

    pompes = Pompe.objects.filter(actif=True).select_related("citerne").order_by("nom")
    pompistes = Vendeur.objects.filter(statut="actif").order_by("firstname", "lastname")

    pompe_id = _parse_int_input(request.GET.get("pompe"))
    pompiste_id = _parse_int_input(request.GET.get("pompiste"))

    affectations = PompeAffectation.objects.select_related("pompe__citerne", "pompiste")
    affectations = affectations.filter(start_time__date__lte=period_end).filter(
        Q(end_time__isnull=True) | Q(end_time__date__gte=period_start)
    )
    period_sales = VenteCarburant.objects.filter(date__date__range=(period_start, period_end)).select_related(
        "pompe__citerne", "vendeur", "affectation__pompiste"
    )

    if pompe_id:
        affectations = affectations.filter(pompe_id=pompe_id)
        period_sales = period_sales.filter(pompe_id=pompe_id)
    if pompiste_id:
        affectations = affectations.filter(pompiste_id=pompiste_id)
        period_sales = period_sales.filter(
            Q(affectation__pompiste_id=pompiste_id) | Q(affectation__isnull=True, vendeur_id=pompiste_id)
        )

    affectation_rows = []
    for affectation in affectations.order_by("-start_time"):
        summary = affectation.sales_summary(period_start, period_end)
        if summary["nb_ventes"] or affectation.overlaps_period(period_start, period_end):
            affectation_rows.append({
                "affectation": affectation,
                "summary": summary,
            })

    pompiste_rows = []
    for pompiste in pompistes:
        if pompiste_id and str(pompiste.pk) != str(pompiste_id):
            continue
        ventes = _sales_for_pompiste(period_sales, pompiste)
        summary = ventes.aggregate(
            total_litres=Sum("litres_vendus"),
            total_montant=Sum("montant_total"),
        )
        nb_ventes = ventes.count()
        if nb_ventes == 0:
            continue
        pompiste_rows.append({
            "pompiste": pompiste,
            "pompes": ", ".join(sorted(set(ventes.values_list("pompe__nom", flat=True)))),
            "nb_ventes": nb_ventes,
            "total_litres": summary["total_litres"] or Decimal("0.000"),
            "total_montant": summary["total_montant"] or Decimal("0.00"),
        })

    ventes_jour = period_sales.filter(date__date=today)
    day_stats = ventes_jour.aggregate(
        total_litres=Sum("litres_vendus"),
        total_montant=Sum("montant_total"),
    )
    period_stats = period_sales.aggregate(
        total_litres=Sum("litres_vendus"),
        total_montant=Sum("montant_total"),
    )

    return render(request, "carburant/rapport_pompistes.html", {
        "pompes": pompes,
        "pompistes": pompistes,
        "affectation_rows": affectation_rows,
        "pompiste_rows": pompiste_rows,
        "period_start": period_start,
        "period_end": period_end,
        "selected_pompe": pompe_id,
        "selected_pompiste": pompiste_id,
        "day_stats": {
            "nb_ventes": ventes_jour.count(),
            "total_litres": day_stats["total_litres"] or Decimal("0.000"),
            "total_montant": day_stats["total_montant"] or Decimal("0.00"),
        },
        "period_stats": {
            "nb_ventes": period_sales.count(),
            "total_litres": period_stats["total_litres"] or Decimal("0.000"),
            "total_montant": period_stats["total_montant"] or Decimal("0.00"),
        },
        "today": today,
    })
