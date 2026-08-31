from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count, Sum
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .models import (
    Laveur,
    LavageVehicule,
    ModePaiementLavage,
    ProprietaireVehicule,
    StatutLavage,
    TarifLavage,
    Vehicule,
)


def _parse_date(value, default):
    if not value:
        return default
    for fmt in ('%Y-%m-%d', '%d/%m/%Y'):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return default


def _parse_int(value):
    if value in (None, ''):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@login_required
def dashboard(request):
    today = timezone.localdate()
    start_date = _parse_date(request.GET.get('start_date'), today)
    end_date = _parse_date(request.GET.get('end_date'), today)
    if start_date > end_date:
        start_date, end_date = end_date, start_date

    message = None
    message_type = 'success'

    if request.method == 'POST' and request.POST.get('action') == 'create_lavage':
        try:
            vehicule = get_object_or_404(Vehicule, pk=int(request.POST.get('vehicule_id', '0')), actif=True)
            tarif = get_object_or_404(TarifLavage.objects.select_related('categorie'), pk=int(request.POST.get('tarif_id', '0')), actif=True)
            laveur = None
            laveur_id = request.POST.get('laveur_id', '').strip()
            if laveur_id:
                laveur = get_object_or_404(Laveur, pk=int(laveur_id), actif=True)
            if vehicule.categorie_id != tarif.categorie_id:
                raise ValueError('Le tarif sélectionné ne correspond pas à la catégorie du véhicule.')

            prix_personnalise = request.POST.get('prix_applique', '').strip()
            prix_applique = tarif.prix
            if prix_personnalise:
                prix_applique = Decimal(prix_personnalise.replace(',', '.'))
                if prix_applique <= 0:
                    raise ValueError('Le prix appliqué doit être positif.')

            lavage = LavageVehicule.objects.create(
                vehicule=vehicule,
                tarif=tarif,
                laveur=laveur,
                prix_applique=prix_applique,
                mode_paiement=request.POST.get('mode_paiement', ModePaiementLavage.ESPECES),
                statut=request.POST.get('statut', StatutLavage.RECU),
                observations=request.POST.get('observations', '').strip(),
            )
            message = f'✅ Lavage enregistré : {lavage.reference} pour {vehicule.immatriculation}.'
        except (ValueError, InvalidOperation) as exc:
            message = f'❌ Erreur : {exc}'
            message_type = 'danger'

    lavages_periode = LavageVehicule.objects.select_related(
        'vehicule__proprietaire',
        'vehicule__categorie',
        'tarif',
        'laveur',
    ).filter(date_reception__date__range=(start_date, end_date))
    lavages_jour = LavageVehicule.objects.filter(date_reception__date=today)
    lavages_affectes_periode = lavages_periode.exclude(laveur__isnull=True)

    stats = {
        'nb_vehicules_jour': lavages_jour.count(),
        'ca_jour': lavages_jour.aggregate(total=Sum('prix_applique'))['total'] or Decimal('0.00'),
        'nb_vehicules_periode': lavages_periode.count(),
        'ca_periode': lavages_periode.aggregate(total=Sum('prix_applique'))['total'] or Decimal('0.00'),
        'nb_termines_periode': lavages_periode.filter(statut__in=[StatutLavage.TERMINE, StatutLavage.LIVRE]).count(),
        'nb_affectes_periode': lavages_affectes_periode.count(),
        'panier_moyen': lavages_periode.aggregate(avg=Avg('prix_applique'))['avg'] or Decimal('0.00'),
        'nb_laveurs': Laveur.objects.filter(actif=True).count(),
        'nb_proprietaires': ProprietaireVehicule.objects.count(),
        'nb_vehicules': Vehicule.objects.filter(actif=True).count(),
        'nb_tarifs': TarifLavage.objects.filter(actif=True).count(),
    }

    repartition_categories = lavages_periode.values(
        'vehicule__categorie__nom'
    ).annotate(
        total=Count('id'),
        montant=Sum('prix_applique'),
    ).order_by('-total', 'vehicule__categorie__nom')[:6]

    performance_laveurs = lavages_affectes_periode.values(
        'laveur__nom_complet'
    ).annotate(
        total=Count('id'),
        montant=Sum('prix_applique'),
    ).order_by('-total', 'laveur__nom_complet')[:6]

    context = {
        'message': message,
        'message_type': message_type,
        'today': today,
        'start_date': start_date,
        'end_date': end_date,
        'stats': stats,
        'laveurs': Laveur.objects.filter(actif=True).order_by('nom_complet'),
        'vehicles': Vehicule.objects.select_related('proprietaire', 'categorie').filter(actif=True).order_by('immatriculation'),
        'tarifs': TarifLavage.objects.select_related('categorie').filter(actif=True).order_by('categorie__nom', 'type_service'),
        'lavages': lavages_periode.order_by('-date_reception')[:25],
        'recent_lavages': LavageVehicule.objects.select_related('vehicule__proprietaire', 'tarif', 'laveur').order_by('-date_reception')[:10],
        'categories_data': repartition_categories,
        'performance_laveurs': performance_laveurs,
        'mode_paiement_choices': ModePaiementLavage.choices,
        'statut_choices': StatutLavage.choices,
    }
    return render(request, 'laverie/dashboard.html', context)


@login_required
def rapport_laveurs(request):
    today = timezone.localdate()
    start_date = _parse_date(request.GET.get('start_date'), today.replace(day=1))
    end_date = _parse_date(request.GET.get('end_date'), today)
    if start_date > end_date:
        start_date, end_date = end_date, start_date

    laveur_id = _parse_int(request.GET.get('laveur'))

    laveurs = Laveur.objects.filter(actif=True).order_by('nom_complet')
    lavages_periode = LavageVehicule.objects.select_related(
        'vehicule__proprietaire',
        'vehicule__categorie',
        'tarif',
        'laveur',
    ).filter(date_reception__date__range=(start_date, end_date))
    lavages_jour = lavages_periode.filter(date_reception__date=today)

    if laveur_id:
        lavages_periode = lavages_periode.filter(laveur_id=laveur_id)
        lavages_jour = lavages_jour.filter(laveur_id=laveur_id)

    lavages_affectes = lavages_periode.exclude(laveur__isnull=True)
    synthese_laveurs = []
    for laveur in laveurs:
        if laveur_id and laveur.pk != laveur_id:
            continue
        lavages_laveur = lavages_periode.filter(laveur=laveur)
        total_lavages = lavages_laveur.count()
        if total_lavages == 0:
            continue
        aggregats = lavages_laveur.aggregate(
            chiffre_affaires=Sum('prix_applique'),
            panier_moyen=Avg('prix_applique'),
        )
        synthese_laveurs.append({
            'laveur': laveur,
            'total_lavages': total_lavages,
            'chiffre_affaires': aggregats['chiffre_affaires'] or Decimal('0.00'),
            'panier_moyen': aggregats['panier_moyen'] or Decimal('0.00'),
            'nb_termines': lavages_laveur.filter(statut__in=[StatutLavage.TERMINE, StatutLavage.LIVRE]).count(),
            'vehicules': ', '.join(sorted(set(lavages_laveur.values_list('vehicule__immatriculation', flat=True)))),
        })

    stats_jour = lavages_jour.aggregate(
        chiffre_affaires=Sum('prix_applique'),
        panier_moyen=Avg('prix_applique'),
    )
    stats_periode = lavages_periode.aggregate(
        chiffre_affaires=Sum('prix_applique'),
        panier_moyen=Avg('prix_applique'),
    )

    context = {
        'today': today,
        'start_date': start_date,
        'end_date': end_date,
        'laveurs': laveurs,
        'selected_laveur': laveur_id,
        'synthese_laveurs': synthese_laveurs,
        'lavages': lavages_periode.order_by('-date_reception')[:100],
        'stats_jour': {
            'nb_lavages': lavages_jour.count(),
            'chiffre_affaires': stats_jour['chiffre_affaires'] or Decimal('0.00'),
            'panier_moyen': stats_jour['panier_moyen'] or Decimal('0.00'),
        },
        'stats_periode': {
            'nb_lavages': lavages_periode.count(),
            'nb_affectes': lavages_affectes.count(),
            'chiffre_affaires': stats_periode['chiffre_affaires'] or Decimal('0.00'),
            'panier_moyen': stats_periode['panier_moyen'] or Decimal('0.00'),
            'nb_termines': lavages_periode.filter(statut__in=[StatutLavage.TERMINE, StatutLavage.LIVRE]).count(),
        },
    }
    return render(request, 'laverie/rapport_laveurs.html', context)