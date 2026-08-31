from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from achats.models import Supplier
from inventaire.models import Entrepot, Product
from laverie.models import Vehicule

from .models import (
    AffectationEntretien,
    BonSortieAtelier,
    EntretienVehicule,
    PieceConsommee,
    PrioriteEntretien,
    RoleTechnicien,
    StatutBonSortieAtelier,
    StatutEntretien,
    Technicien,
    TypeEntretien,
)


def _parse_date(value, default=None):
    if not value:
        return default
    for fmt in ('%Y-%m-%d', '%d/%m/%Y'):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return default


def _parse_datetime_input(value, default=None):
    if not value:
        return default or timezone.now()
    for fmt in ('%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M'):
        try:
            parsed = datetime.strptime(value, fmt)
            if timezone.is_naive(parsed):
                parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
            return parsed
        except ValueError:
            continue
    return default or timezone.now()


def _total_cost_for_queryset(queryset):
    return sum((entretien.total_cout for entretien in queryset), Decimal('0.00'))


@login_required
def dashboard(request):
    today = timezone.localdate()
    start_date = _parse_date(request.GET.get('start_date'), today)
    end_date = _parse_date(request.GET.get('end_date'), today)
    if start_date > end_date:
        start_date, end_date = end_date, start_date

    message = None
    message_type = 'success'

    if request.method == 'POST':
        action = request.POST.get('action')
        try:
            if action == 'create_entretien':
                vehicule = get_object_or_404(Vehicule, pk=int(request.POST.get('vehicule_id', '0')), actif=True)
                type_entretien = get_object_or_404(TypeEntretien, pk=int(request.POST.get('type_entretien_id', '0')), actif=True)

                kilometrage_raw = request.POST.get('kilometrage', '').strip()
                kilometrage = int(kilometrage_raw) if kilometrage_raw else None
                if kilometrage is not None and kilometrage < 0:
                    raise ValueError('Le kilométrage ne peut pas être négatif.')

                cout_main_raw = request.POST.get('cout_main_oeuvre', '').strip()
                cout_pieces_raw = request.POST.get('cout_pieces', '').strip()
                cout_main_oeuvre = Decimal(cout_main_raw.replace(',', '.')) if cout_main_raw else Decimal('0.00')
                cout_pieces = Decimal(cout_pieces_raw.replace(',', '.')) if cout_pieces_raw else Decimal('0.00')
                if cout_main_oeuvre < 0 or cout_pieces < 0:
                    raise ValueError('Les coûts ne peuvent pas être négatifs.')

                date_prevue_raw = request.POST.get('date_prevue', '').strip()
                date_prevue = _parse_date(date_prevue_raw) if date_prevue_raw else None

                entretien = EntretienVehicule.objects.create(
                    vehicule=vehicule,
                    type_entretien=type_entretien,
                    priorite=request.POST.get('priorite', PrioriteEntretien.NORMALE),
                    statut=request.POST.get('statut', StatutEntretien.RECU),
                    kilometrage=kilometrage,
                    date_prevue=date_prevue,
                    description_panne=request.POST.get('description_panne', '').strip(),
                    travaux_effectues=request.POST.get('travaux_effectues', '').strip(),
                    cout_main_oeuvre=cout_main_oeuvre,
                    cout_pieces=cout_pieces,
                    observations=request.POST.get('observations', '').strip(),
                )

                technicien_id = request.POST.get('technicien_id', '').strip()
                if technicien_id:
                    technicien = get_object_or_404(Technicien, pk=int(technicien_id), actif=True)
                    AffectationEntretien.objects.create(
                        entretien=entretien,
                        technicien=technicien,
                        role=request.POST.get('role', RoleTechnicien.PRINCIPAL),
                        start_time=timezone.now(),
                        notes='Affectation initiale depuis le tableau de bord.',
                    )

                message = f'✅ Entretien enregistré : {entretien.reference} pour {vehicule.immatriculation}.'

            elif action == 'assign_technicien':
                entretien = get_object_or_404(EntretienVehicule, pk=int(request.POST.get('entretien_id', '0')))
                technicien = get_object_or_404(Technicien, pk=int(request.POST.get('technicien_assign_id', '0')), actif=True)
                start_time = _parse_datetime_input(request.POST.get('start_time'), timezone.now())
                AffectationEntretien.objects.create(
                    entretien=entretien,
                    technicien=technicien,
                    role=request.POST.get('assign_role', RoleTechnicien.ASSISTANT),
                    start_time=start_time,
                    notes=request.POST.get('assign_notes', '').strip(),
                )
                if entretien.statut in [StatutEntretien.RECU, StatutEntretien.PLANIFIE, StatutEntretien.DIAGNOSTIC]:
                    entretien.statut = StatutEntretien.EN_COURS
                    if entretien.date_debut is None:
                        entretien.date_debut = start_time
                    entretien.save(update_fields=['statut', 'date_debut'])
                message = f'✅ {technicien.nom_complet} est affecté à {entretien.reference}.'

            elif action == 'cloturer_affectation':
                affectation = get_object_or_404(AffectationEntretien, pk=int(request.POST.get('affectation_id', '0')))
                affectation.end_time = _parse_datetime_input(request.POST.get('end_time'), timezone.now())
                close_notes = request.POST.get('close_notes', '').strip()
                if close_notes:
                    affectation.notes = f"{affectation.notes}\n{close_notes}".strip()
                affectation.save()
                message = f'✅ Affectation clôturée pour {affectation.technicien.nom_complet}.'

            elif action == 'add_piece':
                entretien = get_object_or_404(EntretienVehicule, pk=int(request.POST.get('piece_entretien_id', '0')))
                produit = get_object_or_404(Product, pk=int(request.POST.get('produit_id', '0')))
                fournisseur_id = request.POST.get('fournisseur_id', '').strip()
                fournisseur = None
                if fournisseur_id:
                    fournisseur = get_object_or_404(Supplier, pk=int(fournisseur_id))

                quantite = int(request.POST.get('quantite_piece', '1'))
                prix_unitaire_raw = request.POST.get('prix_unitaire_piece', '').strip()
                prix_unitaire = Decimal(prix_unitaire_raw.replace(',', '.')) if prix_unitaire_raw else Decimal('0.00')
                if prix_unitaire < 0:
                    raise ValueError('Le prix unitaire ne peut pas être négatif.')

                piece = PieceConsommee.objects.create(
                    entretien=entretien,
                    produit=produit,
                    fournisseur=fournisseur,
                    quantite=quantite,
                    prix_unitaire=prix_unitaire,
                    commentaire=request.POST.get('piece_commentaire', '').strip(),
                )
                message = f'✅ Pièce enregistrée : {piece.produit.name} x{piece.quantite} sur {entretien.reference}.'

            elif action == 'create_bon_sortie':
                entretien = get_object_or_404(EntretienVehicule, pk=int(request.POST.get('sortie_entretien_id', '0')))
                produit = get_object_or_404(Product, pk=int(request.POST.get('sortie_produit_id', '0')))
                entrepot = get_object_or_404(Entrepot, pk=int(request.POST.get('entrepot_source_id', '0')))
                fournisseur_id = request.POST.get('sortie_fournisseur_id', '').strip()
                fournisseur = get_object_or_404(Supplier, pk=int(fournisseur_id)) if fournisseur_id else None
                quantite = int(request.POST.get('sortie_quantite', '1'))
                prix_unitaire_raw = request.POST.get('sortie_prix_unitaire', '').strip()
                prix_unitaire = Decimal(prix_unitaire_raw.replace(',', '.')) if prix_unitaire_raw else Decimal('0.00')
                if prix_unitaire < 0:
                    raise ValueError('Le prix unitaire ne peut pas être négatif.')

                bon_sortie = BonSortieAtelier.objects.create(
                    entretien=entretien,
                    fournisseur=fournisseur,
                    entrepot_source=entrepot,
                    notes=request.POST.get('sortie_notes', '').strip(),
                )
                PieceConsommee.objects.create(
                    entretien=entretien,
                    bon_sortie=bon_sortie,
                    produit=produit,
                    fournisseur=fournisseur,
                    quantite=quantite,
                    prix_unitaire=prix_unitaire,
                    commentaire='Ligne créée depuis le tableau de bord atelier.',
                )
                bon_sortie.valider()
                message = f'✅ Bon de sortie validé : {bon_sortie.reference} pour {entretien.reference}.'
        except (ValueError, InvalidOperation, Http404) as exc:
            message = f'❌ Erreur : {exc}'
            message_type = 'danger'

    entretiens_periode = EntretienVehicule.objects.select_related(
        'vehicule__proprietaire',
        'vehicule__categorie',
        'type_entretien',
    ).prefetch_related('affectations__technicien', 'pieces__produit', 'pieces__fournisseur').filter(date_reception__date__range=(start_date, end_date))
    entretiens_jour = EntretienVehicule.objects.prefetch_related('pieces').filter(date_reception__date=today)
    affectations_actives = AffectationEntretien.objects.filter(end_time__isnull=True).select_related(
        'entretien__vehicule',
        'entretien__type_entretien',
        'technicien',
    ).order_by('entretien__date_reception')

    type_map = {}
    for entretien in entretiens_periode:
        key = entretien.type_entretien.nom
        if key not in type_map:
            type_map[key] = {'type_entretien__nom': key, 'total': 0, 'montant_total': Decimal('0.00')}
        type_map[key]['total'] += 1
        type_map[key]['montant_total'] += entretien.total_cout
    type_rows = sorted(type_map.values(), key=lambda row: (-row['total'], row['type_entretien__nom']))

    performance_techniciens = []
    for technicien in Technicien.objects.filter(actif=True).order_by('nom_complet'):
        technicien_orders = entretiens_periode.filter(affectations__technicien=technicien).distinct()
        total_entretiens = technicien_orders.count()
        if total_entretiens == 0:
            continue
        performance_techniciens.append({
            'technicien': technicien,
            'total_entretiens': total_entretiens,
            'urgents': technicien_orders.filter(priorite=PrioriteEntretien.URGENTE).count(),
            'montant_total': _total_cost_for_queryset(technicien_orders),
        })
    performance_techniciens.sort(key=lambda row: (-row['total_entretiens'], row['technicien'].nom_complet))

    stats = {
        'nb_entretiens_jour': entretiens_jour.count(),
        'cout_jour': _total_cost_for_queryset(entretiens_jour),
        'nb_entretiens_periode': entretiens_periode.count(),
        'cout_periode': _total_cost_for_queryset(entretiens_periode),
        'nb_termines_periode': entretiens_periode.filter(statut__in=[StatutEntretien.TERMINE, StatutEntretien.LIVRE]).count(),
        'nb_urgents_periode': entretiens_periode.filter(priorite=PrioriteEntretien.URGENTE).count(),
        'nb_techniciens': Technicien.objects.filter(actif=True).count(),
        'nb_affectations_actives': affectations_actives.count(),
        'nb_bons_sortie': BonSortieAtelier.objects.filter(date_sortie__date__range=(start_date, end_date)).count(),
        'valeur_bons_sortie': sum((bon.montant_total for bon in BonSortieAtelier.objects.prefetch_related('lignes').filter(date_sortie__date__range=(start_date, end_date))), Decimal('0.00')),
        'nb_pieces_consommees': PieceConsommee.objects.filter(created_at__date__range=(start_date, end_date)).aggregate(total=Sum('quantite'))['total'] or 0,
    }

    context = {
        'message': message,
        'message_type': message_type,
        'today': today,
        'start_date': start_date,
        'end_date': end_date,
        'stats': stats,
        'vehicules': Vehicule.objects.select_related('proprietaire', 'categorie').filter(actif=True).order_by('immatriculation'),
        'types_entretien': TypeEntretien.objects.filter(actif=True).order_by('nom'),
        'techniciens': Technicien.objects.filter(actif=True).order_by('nom_complet'),
        'produits': Product.objects.select_related('category').order_by('name')[:200],
        'fournisseurs': Supplier.objects.order_by('name'),
        'entrepots': Entrepot.objects.order_by('name'),
        'entretiens': entretiens_periode.order_by('-date_reception')[:25],
        'recent_entretiens': EntretienVehicule.objects.select_related('vehicule__proprietaire', 'type_entretien').prefetch_related('affectations__technicien', 'pieces__produit').order_by('-date_reception')[:10],
        'assignable_entretiens': EntretienVehicule.objects.select_related('vehicule', 'type_entretien').exclude(statut=StatutEntretien.LIVRE).order_by('-date_reception')[:25],
        'active_assignments': affectations_actives,
        'recent_bons_sortie': BonSortieAtelier.objects.select_related('entretien__vehicule', 'fournisseur', 'entrepot_source').prefetch_related('lignes__produit').order_by('-date_sortie')[:10],
        'recent_pieces': PieceConsommee.objects.select_related('entretien__vehicule', 'produit', 'fournisseur', 'bon_sortie').order_by('-created_at')[:10],
        'repartition_types': type_rows[:6],
        'performance_techniciens': performance_techniciens[:6],
        'priorite_choices': PrioriteEntretien.choices,
        'statut_choices': StatutEntretien.choices,
        'statut_bon_sortie_valide': StatutBonSortieAtelier.VALIDE,
        'role_choices': RoleTechnicien.choices,
        'default_assignment_start': timezone.localtime().strftime('%Y-%m-%dT%H:%M'),
    }
    return render(request, 'entretien/dashboard.html', context)


@login_required
def rapport_techniciens(request):
    today = timezone.localdate()
    start_date = _parse_date(request.GET.get('start_date'), today.replace(day=1))
    end_date = _parse_date(request.GET.get('end_date'), today)
    if start_date > end_date:
        start_date, end_date = end_date, start_date

    technicien_id_raw = request.GET.get('technicien')
    technicien_id = int(technicien_id_raw) if technicien_id_raw and technicien_id_raw.isdigit() else None

    techniciens = Technicien.objects.filter(actif=True).order_by('nom_complet')
    entretiens_periode = EntretienVehicule.objects.select_related(
        'vehicule__proprietaire',
        'vehicule__categorie',
        'type_entretien',
    ).prefetch_related('affectations__technicien').filter(date_reception__date__range=(start_date, end_date))
    affectations_periode = AffectationEntretien.objects.select_related(
        'entretien__vehicule',
        'entretien__type_entretien',
        'technicien',
    ).filter(start_time__date__lte=end_date).filter(
        Q(end_time__isnull=True) | Q(end_time__date__gte=start_date)
    )

    if technicien_id:
        entretiens_periode = entretiens_periode.filter(affectations__technicien_id=technicien_id).distinct()
        affectations_periode = affectations_periode.filter(technicien_id=technicien_id)

    entretiens_jour = entretiens_periode.filter(date_reception__date=today)
    synthese_techniciens = []
    for technicien in techniciens:
        if technicien_id and technicien.pk != technicien_id:
            continue
        orders = entretiens_periode.filter(affectations__technicien=technicien).distinct()
        total_entretiens = orders.count()
        if total_entretiens == 0:
            continue
        synthese_techniciens.append({
            'technicien': technicien,
            'total_entretiens': total_entretiens,
            'nb_termines': orders.filter(statut__in=[StatutEntretien.TERMINE, StatutEntretien.LIVRE]).count(),
            'nb_urgents': orders.filter(priorite=PrioriteEntretien.URGENTE).count(),
            'affectations_actives': affectations_periode.filter(technicien=technicien, end_time__isnull=True).count(),
            'vehicules': ', '.join(sorted(set(orders.values_list('vehicule__immatriculation', flat=True)))),
            'cout_total': _total_cost_for_queryset(orders),
        })

    context = {
        'today': today,
        'start_date': start_date,
        'end_date': end_date,
        'techniciens': techniciens,
        'selected_technicien': technicien_id,
        'synthese_techniciens': synthese_techniciens,
        'affectation_rows': affectations_periode.order_by('-start_time')[:100],
        'stats_jour': {
            'nb_entretiens': entretiens_jour.count(),
            'cout_total': _total_cost_for_queryset(entretiens_jour),
        },
        'stats_periode': {
            'nb_entretiens': entretiens_periode.count(),
            'nb_urgents': entretiens_periode.filter(priorite=PrioriteEntretien.URGENTE).count(),
            'nb_termines': entretiens_periode.filter(statut__in=[StatutEntretien.TERMINE, StatutEntretien.LIVRE]).count(),
            'cout_total': _total_cost_for_queryset(entretiens_periode),
            'nb_affectations': affectations_periode.count(),
        },
    }
    return render(request, 'entretien/rapport_techniciens.html', context)
