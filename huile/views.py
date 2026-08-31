from decimal import Decimal, InvalidOperation
import datetime

from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .models import (
	ApprovisionnementHuile,
	ModeReglement,
	ProduitHuile,
	ReleveJournalierHuile,
	TypeHuile,
	VenteHuile,
)


@login_required
def dashboard(request):
	today = timezone.localdate()
	message = None
	message_type = 'success'

	if request.method == 'POST' and request.POST.get('action') == 'setup_initiale':
		try:
			if ProduitHuile.objects.exists():
				raise ValueError('La configuration huile existe déjà.')

			setups = [
				{
					'nom': request.POST.get('product_1_nom', 'Quartz 5000').strip() or 'Quartz 5000',
					'marque': request.POST.get('product_1_marque', 'TotalEnergies').strip() or 'TotalEnergies',
					'type_huile': request.POST.get('product_1_type', TypeHuile.MOTEUR),
					'viscosite': request.POST.get('product_1_viscosite', '20W50').strip(),
					'contenance_litres': Decimal(request.POST.get('product_1_contenance', '5').replace(',', '.')),
					'stock_unites': int(request.POST.get('product_1_stock', '15')),
					'stock_alerte': int(request.POST.get('product_1_alerte', '5')),
					'prix_achat_unitaire': Decimal(request.POST.get('product_1_achat', '14000').replace(',', '.')),
					'prix_vente_unitaire': Decimal(request.POST.get('product_1_vente', '18000').replace(',', '.')),
				},
				{
					'nom': request.POST.get('product_2_nom', 'Rimula').strip() or 'Rimula',
					'marque': request.POST.get('product_2_marque', 'Shell').strip() or 'Shell',
					'type_huile': request.POST.get('product_2_type', TypeHuile.MOTEUR),
					'viscosite': request.POST.get('product_2_viscosite', '15W40').strip(),
					'contenance_litres': Decimal(request.POST.get('product_2_contenance', '1').replace(',', '.')),
					'stock_unites': int(request.POST.get('product_2_stock', '24')),
					'stock_alerte': int(request.POST.get('product_2_alerte', '8')),
					'prix_achat_unitaire': Decimal(request.POST.get('product_2_achat', '3500').replace(',', '.')),
					'prix_vente_unitaire': Decimal(request.POST.get('product_2_vente', '5000').replace(',', '.')),
				},
			]

			for setup in setups:
				if setup['contenance_litres'] <= 0 or setup['prix_achat_unitaire'] <= 0 or setup['prix_vente_unitaire'] <= 0:
					raise ValueError('Les contenances et prix doivent être positifs.')
				if setup['stock_unites'] < 0 or setup['stock_alerte'] < 0:
					raise ValueError('Les stocks et seuils ne peuvent pas être négatifs.')
				ProduitHuile.objects.create(**setup, actif=True)

			message = 'Configuration initiale huile créée avec succès.'
		except (ValueError, InvalidOperation) as exc:
			message = f'Erreur : {exc}'
			message_type = 'danger'

	produits = ProduitHuile.objects.filter(actif=True).order_by('type_huile', 'marque', 'nom')
	ventes_jour = VenteHuile.objects.filter(date__date=today)
	appros_mois = ApprovisionnementHuile.objects.filter(date__year=today.year, date__month=today.month)

	stats = {
		'nb_ventes_jour': ventes_jour.count(),
		'unites_vendues_jour': ventes_jour.aggregate(total=Sum('quantite_unites'))['total'] or 0,
		'montant_jour': ventes_jour.aggregate(total=Sum('montant_total'))['total'] or Decimal('0.00'),
		'unites_appro_mois': appros_mois.aggregate(total=Sum('quantite_unites'))['total'] or 0,
	}

	recent_sales = VenteHuile.objects.select_related('produit', 'vendeur').order_by('-date')[:10]
	return render(request, 'huile/dashboard.html', {
		'produits': produits,
		'stats': stats,
		'recent_sales': recent_sales,
		'message': message,
		'message_type': message_type,
		'setup_required': not produits.exists(),
		'type_huile_choices': TypeHuile.choices,
	})


@login_required
def pos(request):
	produits = ProduitHuile.objects.filter(actif=True).order_by('marque', 'nom')
	message = None
	message_type = 'success'

	if not produits.exists():
		return render(request, 'huile/pos.html', {
			'produits': produits,
			'modes': ModeReglement.choices,
			'message': 'Aucun produit huile actif configuré. Initialisez le stock huile.',
			'message_type': 'danger',
			'setup_required': True,
		})

	if request.method == 'POST' and request.POST.get('action') == 'vente':
		try:
			produit = get_object_or_404(ProduitHuile, pk=int(request.POST.get('produit_id', '0')), actif=True)
			quantity = int(request.POST.get('quantite_unites', '0'))
			price = Decimal(request.POST.get('prix_unitaire', '0').replace(',', '.'))

			if quantity <= 0 or price <= 0:
				raise ValueError('La quantité et le prix doivent être positifs.')
			if produit.stock_unites < quantity:
				raise ValueError(f'Stock insuffisant. Disponible : {produit.stock_unites} unité(s).')

			vendeur = None
			vendeur_id = request.session.get('vendeur_id')
			if vendeur_id:
				from vendeurs.models import Vendeur
				vendeur = Vendeur.objects.filter(pk=vendeur_id).first()

			VenteHuile.objects.create(
				produit=produit,
				quantite_unites=quantity,
				prix_unitaire=price,
				mode_paiement=request.POST.get('mode_paiement', ModeReglement.ESPECES),
				client_info=request.POST.get('client_info', '').strip(),
				immatriculation=request.POST.get('immatriculation', '').strip(),
				vendeur=vendeur,
				notes=request.POST.get('notes', '').strip(),
			)
			message = f'Vente huile enregistrée : {quantity} unité(s).'
		except (ValueError, InvalidOperation) as exc:
			message = f'Erreur : {exc}'
			message_type = 'danger'

	return render(request, 'huile/pos.html', {
		'produits': produits,
		'modes': ModeReglement.choices,
		'message': message,
		'message_type': message_type,
		'setup_required': False,
	})


@login_required
def approvisionnements(request):
	produits = ProduitHuile.objects.filter(actif=True).order_by('marque', 'nom')
	message = None
	message_type = 'success'

	if not produits.exists():
		return render(request, 'huile/approvisionnements.html', {
			'produits': produits,
			'modes': ModeReglement.choices,
			'liste': [],
			'message': 'Aucun produit huile actif configuré. Initialisez le stock huile.',
			'message_type': 'danger',
			'setup_required': True,
		})

	if request.method == 'POST' and request.POST.get('action') == 'appro':
		try:
			produit = get_object_or_404(ProduitHuile, pk=int(request.POST.get('produit_id', '0')), actif=True)
			quantity = int(request.POST.get('quantite_unites', '0'))
			purchase_price = Decimal(request.POST.get('prix_achat_unitaire', '0').replace(',', '.'))
			supplier = request.POST.get('fournisseur', '').strip()

			if quantity <= 0 or purchase_price <= 0:
				raise ValueError('La quantité et le prix doivent être positifs.')
			if not supplier:
				raise ValueError('Le fournisseur est obligatoire.')

			ApprovisionnementHuile.objects.create(
				produit=produit,
				quantite_unites=quantity,
				prix_achat_unitaire=purchase_price,
				fournisseur=supplier,
				mode_reglement=request.POST.get('mode_reglement', ModeReglement.ESPECES),
				notes=request.POST.get('notes', '').strip(),
			)
			message = f'Approvisionnement huile enregistré : {quantity} unité(s).'
		except (ValueError, InvalidOperation) as exc:
			message = f'Erreur : {exc}'
			message_type = 'danger'

	liste = ApprovisionnementHuile.objects.select_related('produit').order_by('-date')[:50]
	return render(request, 'huile/approvisionnements.html', {
		'produits': produits,
		'modes': ModeReglement.choices,
		'liste': liste,
		'message': message,
		'message_type': message_type,
		'setup_required': False,
	})


@login_required
def api_produit_info(request, produit_id):
	produit = get_object_or_404(ProduitHuile, pk=produit_id, actif=True)
	return JsonResponse({
		'produit_nom': f'{produit.marque} {produit.nom}',
		'type_huile': produit.get_type_huile_display(),
		'stock_unites': produit.stock_unites,
		'stock_litres': float(produit.stock_total_litres),
		'prix_achat_unitaire': float(produit.prix_achat_unitaire),
		'prix_vente_unitaire': float(produit.prix_vente_unitaire),
	})


@login_required
def rapport_journalier_produit_print(request):
	produits = ProduitHuile.objects.filter(actif=True).order_by('marque', 'nom')
	selected_product = None
	selected_date = timezone.localdate()

	date_value = request.GET.get('date')
	if date_value:
		try:
			selected_date = datetime.datetime.strptime(date_value, '%Y-%m-%d').date()
		except ValueError:
			pass

	product_id = request.GET.get('produit')
	if product_id:
		try:
			selected_product = produits.get(pk=int(product_id))
		except (ProduitHuile.DoesNotExist, ValueError):
			selected_product = None
	elif produits.exists():
		selected_product = produits.first()

	ventes = VenteHuile.objects.none()
	total_quantite = 0
	total_litres = Decimal('0.00')
	total_montant = Decimal('0.00')
	releve = None

	if selected_product:
		ventes = VenteHuile.objects.filter(produit=selected_product, date__date=selected_date).order_by('date')
		aggregate = ventes.aggregate(total_quantite=Sum('quantite_unites'), total_montant=Sum('montant_total'))
		total_quantite = aggregate['total_quantite'] or 0
		total_litres = Decimal(total_quantite) * selected_product.contenance_litres
		total_montant = aggregate['total_montant'] or Decimal('0.00')
		releve = ReleveJournalierHuile.objects.filter(produit=selected_product, date=selected_date).first()

	return render(request, 'huile/rapport_journalier_print.html', {
		'produits': produits,
		'selected_product': selected_product,
		'selected_date': selected_date,
		'ventes': ventes,
		'total_quantite': total_quantite,
		'total_litres': total_litres,
		'total_montant': total_montant,
		'releve': releve,
	})

# Create your views here.
