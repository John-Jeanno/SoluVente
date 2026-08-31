from decimal import Decimal, InvalidOperation
import datetime

from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .models import (
	ApprovisionnementGaz,
	FormatBouteilleGaz,
	ModeReglement,
	ReleveJournalierGaz,
	TypeGaz,
	TypeOperationGaz,
	VenteGaz,
)


@login_required
def dashboard(request):
	today = timezone.localdate()
	message = None
	message_type = 'success'

	if request.method == 'POST' and request.POST.get('action') == 'setup_initiale':
		try:
			if FormatBouteilleGaz.objects.exists():
				raise ValueError('La configuration gaz existe déjà.')

			setups = [
				{
					'nom': request.POST.get('format_1_nom', 'Bouteille Butane 6 kg').strip() or 'Bouteille Butane 6 kg',
					'type_gaz': TypeGaz.BUTANE,
					'capacite_kg': Decimal(request.POST.get('format_1_capacite', '6').replace(',', '.')),
					'stock_plein': int(request.POST.get('format_1_stock_plein', '12')),
					'stock_vide': int(request.POST.get('format_1_stock_vide', '5')),
					'stock_alerte': int(request.POST.get('format_1_alerte', '4')),
					'prix_recharge': Decimal(request.POST.get('format_1_recharge', '5500').replace(',', '.')),
					'prix_bouteille_pleine': Decimal(request.POST.get('format_1_pleine', '18000').replace(',', '.')),
				},
				{
					'nom': request.POST.get('format_2_nom', 'Bouteille Butane 12.5 kg').strip() or 'Bouteille Butane 12.5 kg',
					'type_gaz': request.POST.get('format_2_type', TypeGaz.BUTANE),
					'capacite_kg': Decimal(request.POST.get('format_2_capacite', '12.5').replace(',', '.')),
					'stock_plein': int(request.POST.get('format_2_stock_plein', '10')),
					'stock_vide': int(request.POST.get('format_2_stock_vide', '3')),
					'stock_alerte': int(request.POST.get('format_2_alerte', '3')),
					'prix_recharge': Decimal(request.POST.get('format_2_recharge', '10500').replace(',', '.')),
					'prix_bouteille_pleine': Decimal(request.POST.get('format_2_pleine', '32000').replace(',', '.')),
				},
			]

			for setup in setups:
				if setup['capacite_kg'] <= 0 or setup['prix_recharge'] <= 0 or setup['prix_bouteille_pleine'] <= 0:
					raise ValueError('Les capacités et prix doivent être positifs.')
				if setup['stock_plein'] < 0 or setup['stock_vide'] < 0 or setup['stock_alerte'] < 0:
					raise ValueError('Les stocks et seuils ne peuvent pas être négatifs.')
				FormatBouteilleGaz.objects.create(**setup, actif=True)

			message = 'Configuration initiale gaz créée avec succès.'
		except (ValueError, InvalidOperation) as exc:
			message = f'Erreur : {exc}'
			message_type = 'danger'

	formats = FormatBouteilleGaz.objects.filter(actif=True).order_by('type_gaz', 'capacite_kg')
	ventes_jour = VenteGaz.objects.filter(date__date=today)
	appros_mois = ApprovisionnementGaz.objects.filter(date__year=today.year, date__month=today.month)

	stats = {
		'nb_ventes_jour': ventes_jour.count(),
		'bouteilles_vendues_jour': ventes_jour.aggregate(total=Sum('quantite_bouteilles'))['total'] or 0,
		'montant_jour': ventes_jour.aggregate(total=Sum('montant_total'))['total'] or Decimal('0.00'),
		'bouteilles_appro_mois': appros_mois.aggregate(total=Sum('quantite_bouteilles'))['total'] or 0,
	}

	recent_sales = VenteGaz.objects.select_related('format_bouteille', 'vendeur').order_by('-date')[:10]
	return render(request, 'gaz/dashboard.html', {
		'formats': formats,
		'stats': stats,
		'recent_sales': recent_sales,
		'message': message,
		'message_type': message_type,
		'setup_required': not formats.exists(),
		'type_gaz_choices': TypeGaz.choices,
	})


@login_required
def pos(request):
	formats = FormatBouteilleGaz.objects.filter(actif=True).order_by('nom')
	message = None
	message_type = 'success'

	if not formats.exists():
		return render(request, 'gaz/pos.html', {
			'formats': formats,
			'modes': ModeReglement.choices,
			'operations': TypeOperationGaz.choices,
			'message': 'Aucun format actif configuré. Initialisez le stock gaz.',
			'message_type': 'danger',
			'setup_required': True,
		})

	if request.method == 'POST' and request.POST.get('action') == 'vente':
		try:
			format_item = get_object_or_404(FormatBouteilleGaz, pk=int(request.POST.get('format_id', '0')), actif=True)
			quantity = int(request.POST.get('quantite_bouteilles', '0'))
			price = Decimal(request.POST.get('prix_unitaire', '0').replace(',', '.'))
			operation = request.POST.get('type_operation', TypeOperationGaz.RECHARGE)

			if quantity <= 0 or price <= 0:
				raise ValueError('La quantité et le prix doivent être positifs.')
			if format_item.stock_plein < quantity:
				raise ValueError(f'Stock insuffisant. Disponible : {format_item.stock_plein} bouteille(s).')

			vendeur = None
			vendeur_id = request.session.get('vendeur_id')
			if vendeur_id:
				from vendeurs.models import Vendeur
				vendeur = Vendeur.objects.filter(pk=vendeur_id).first()

			VenteGaz.objects.create(
				format_bouteille=format_item,
				type_operation=operation,
				quantite_bouteilles=quantity,
				prix_unitaire=price,
				mode_paiement=request.POST.get('mode_paiement', ModeReglement.ESPECES),
				client_info=request.POST.get('client_info', '').strip(),
				telephone_client=request.POST.get('telephone_client', '').strip(),
				vendeur=vendeur,
				notes=request.POST.get('notes', '').strip(),
			)
			message = f'Vente gaz enregistrée : {quantity} bouteille(s).'
		except (ValueError, InvalidOperation) as exc:
			message = f'Erreur : {exc}'
			message_type = 'danger'

	return render(request, 'gaz/pos.html', {
		'formats': formats,
		'modes': ModeReglement.choices,
		'operations': TypeOperationGaz.choices,
		'message': message,
		'message_type': message_type,
		'setup_required': False,
	})


@login_required
def approvisionnements(request):
	formats = FormatBouteilleGaz.objects.filter(actif=True).order_by('nom')
	message = None
	message_type = 'success'

	if not formats.exists():
		return render(request, 'gaz/approvisionnements.html', {
			'formats': formats,
			'modes': ModeReglement.choices,
			'liste': [],
			'message': 'Aucun format actif configuré. Initialisez le stock gaz.',
			'message_type': 'danger',
			'setup_required': True,
		})

	if request.method == 'POST' and request.POST.get('action') == 'appro':
		try:
			format_item = get_object_or_404(FormatBouteilleGaz, pk=int(request.POST.get('format_id', '0')), actif=True)
			quantity = int(request.POST.get('quantite_bouteilles', '0'))
			cost = Decimal(request.POST.get('cout_unitaire', '0').replace(',', '.'))
			supplier = request.POST.get('fournisseur', '').strip()

			if quantity <= 0 or cost <= 0:
				raise ValueError('La quantité et le coût doivent être positifs.')
			if not supplier:
				raise ValueError('Le fournisseur est obligatoire.')

			ApprovisionnementGaz.objects.create(
				format_bouteille=format_item,
				quantite_bouteilles=quantity,
				cout_unitaire=cost,
				fournisseur=supplier,
				mode_reglement=request.POST.get('mode_reglement', ModeReglement.ESPECES),
				notes=request.POST.get('notes', '').strip(),
			)
			message = f'Approvisionnement gaz enregistré : {quantity} bouteille(s).'
		except (ValueError, InvalidOperation) as exc:
			message = f'Erreur : {exc}'
			message_type = 'danger'

	liste = ApprovisionnementGaz.objects.select_related('format_bouteille').order_by('-date')[:50]
	return render(request, 'gaz/approvisionnements.html', {
		'formats': formats,
		'modes': ModeReglement.choices,
		'liste': liste,
		'message': message,
		'message_type': message_type,
		'setup_required': False,
	})


@login_required
def api_format_info(request, format_id):
	format_item = get_object_or_404(FormatBouteilleGaz, pk=format_id, actif=True)
	return JsonResponse({
		'format_nom': format_item.nom,
		'type_gaz': format_item.get_type_gaz_display(),
		'stock_plein': format_item.stock_plein,
		'stock_vide': format_item.stock_vide,
		'prix_recharge': float(format_item.prix_recharge),
		'prix_bouteille_pleine': float(format_item.prix_bouteille_pleine),
	})


@login_required
def rapport_journalier_format_print(request):
	formats = FormatBouteilleGaz.objects.filter(actif=True).order_by('nom')
	selected_format = None
	selected_date = timezone.localdate()

	date_value = request.GET.get('date')
	if date_value:
		try:
			selected_date = datetime.datetime.strptime(date_value, '%Y-%m-%d').date()
		except ValueError:
			pass

	format_id = request.GET.get('format')
	if format_id:
		try:
			selected_format = formats.get(pk=int(format_id))
		except (FormatBouteilleGaz.DoesNotExist, ValueError):
			selected_format = None
	elif formats.exists():
		selected_format = formats.first()

	ventes = VenteGaz.objects.none()
	total_quantite = 0
	total_montant = Decimal('0.00')
	releve = None

	if selected_format:
		ventes = VenteGaz.objects.filter(format_bouteille=selected_format, date__date=selected_date).order_by('date')
		aggregate = ventes.aggregate(total_quantite=Sum('quantite_bouteilles'), total_montant=Sum('montant_total'))
		total_quantite = aggregate['total_quantite'] or 0
		total_montant = aggregate['total_montant'] or Decimal('0.00')
		releve = ReleveJournalierGaz.objects.filter(format_bouteille=selected_format, date=selected_date).first()

	return render(request, 'gaz/rapport_journalier_print.html', {
		'formats': formats,
		'selected_format': selected_format,
		'selected_date': selected_date,
		'ventes': ventes,
		'total_quantite': total_quantite,
		'total_montant': total_montant,
		'releve': releve,
	})

# Create your views here.
