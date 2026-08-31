from django.contrib import admin
from django.contrib.auth import get_user_model
from django.apps import apps
from django.db.models import Avg, Sum
from django.utils import timezone

User = get_user_model()


def format_number(value):
    return f"{int(value or 0):,}".replace(',', ' ')


def format_currency(value):
    return f"{float(value or 0):,.0f} FCFA".replace(',', ' ')


def get_ventes_model_stats(model):
    model_name = model.__name__
    queryset = model.objects.all()

    if model_name == 'Sale':
        total_amount = queryset.aggregate(total=Sum('total'))['total'] or 0
        today_count = queryset.filter(date__date=timezone.localdate()).count()
        return {
            'stat_label': 'CA cumule',
            'stat_value': format_currency(total_amount),
            'stat_detail': f"{format_number(today_count)} vente(s) aujourd'hui",
        }

    if model_name == 'SaleItem':
        total_quantity = queryset.aggregate(total=Sum('quantity'))['total'] or 0
        top_product = queryset.values('product__name').annotate(total=Sum('quantity')).order_by('-total', 'product__name').first()
        return {
            'stat_label': 'Unites vendues',
            'stat_value': format_number(total_quantity),
            'stat_detail': f"Top: {top_product['product__name']}" if top_product else 'Aucune vente',
        }

    if model_name == 'Payment':
        total_amount = queryset.aggregate(total=Sum('amount'))['total'] or 0
        best_method = queryset.values('method').annotate(total=Sum('amount')).order_by('-total', 'method').first()
        method_label = '-'
        if best_method:
            method_label = dict(model._meta.get_field('method').choices).get(best_method['method'], best_method['method'])
        return {
            'stat_label': 'Encaissements',
            'stat_value': format_currency(total_amount),
            'stat_detail': f"Mode dominant: {method_label}",
        }

    if model_name == 'Invoice':
        average_basket = queryset.aggregate(avg=Avg('total'))['avg'] or 0
        return {
            'stat_label': 'Panier moyen',
            'stat_value': format_currency(average_basket),
            'stat_detail': 'Historique des ventes',
        }

    if model_name == 'RealInvoice':
        latest_number = queryset.order_by('-date').values_list('number', flat=True).first()
        return {
            'stat_label': 'Derniere emission',
            'stat_value': latest_number or '-',
            'stat_detail': f"{format_number(queryset.count())} facture(s) emise(s)",
        }

    if model_name == 'CreditNote':
        total_amount = queryset.aggregate(total=Sum('amount'))['total'] or 0
        return {
            'stat_label': 'Montant total',
            'stat_value': format_currency(total_amount),
            'stat_detail': 'Avoirs emis',
        }

    return {}


def get_app_highlights(app_label):
    today = timezone.localdate()

    if app_label == 'ventes':
        sale_model = apps.get_model('ventes', 'Sale')
        sale_item_model = apps.get_model('ventes', 'SaleItem')

        total_sales = sale_model.objects.aggregate(total=Sum('total'))['total'] or 0
        today_sales = sale_model.objects.filter(date__date=today).aggregate(total=Sum('total'))['total'] or 0
        top_product = sale_item_model.objects.values('product__name').annotate(total=Sum('quantity')).order_by('-total', 'product__name').first()

        return [
            {'label': 'CA total', 'value': format_currency(total_sales)},
            {'label': 'Aujourd\'hui', 'value': format_currency(today_sales)},
            {'label': 'Produit vedette', 'value': top_product['product__name'] if top_product else '-'},
        ]

    if app_label == 'gaz':
        format_model = apps.get_model('gaz', 'FormatBouteilleGaz')
        vente_model = apps.get_model('gaz', 'VenteGaz')

        stock_plein = format_model.objects.aggregate(total=Sum('stock_plein'))['total'] or 0
        ventes_jour = vente_model.objects.filter(date__date=today)
        bouteilles_jour = ventes_jour.aggregate(total=Sum('quantite_bouteilles'))['total'] or 0
        ca_jour = ventes_jour.aggregate(total=Sum('montant_total'))['total'] or 0

        return [
            {'label': 'Stock plein', 'value': f"{format_number(stock_plein)} bouteilles"},
            {'label': 'Ventes jour', 'value': f"{format_number(bouteilles_jour)} bouteilles"},
            {'label': 'CA jour', 'value': format_currency(ca_jour)},
        ]

    if app_label == 'huile':
        produit_model = apps.get_model('huile', 'ProduitHuile')
        vente_model = apps.get_model('huile', 'VenteHuile')

        stock_unites = produit_model.objects.aggregate(total=Sum('stock_unites'))['total'] or 0
        ventes_jour = vente_model.objects.filter(date__date=today)
        unites_jour = ventes_jour.aggregate(total=Sum('quantite_unites'))['total'] or 0
        ca_jour = ventes_jour.aggregate(total=Sum('montant_total'))['total'] or 0

        return [
            {'label': 'Stock unités', 'value': f"{format_number(stock_unites)} unités"},
            {'label': 'Ventes jour', 'value': f"{format_number(unites_jour)} unités"},
            {'label': 'CA jour', 'value': format_currency(ca_jour)},
        ]

    if app_label == 'entretien':
        entretien_model = apps.get_model('entretien', 'EntretienVehicule')
        technicien_model = apps.get_model('entretien', 'Technicien')

        ouverts = entretien_model.objects.filter(statut__in=['RECU', 'DIAGNOSTIC', 'PLANIFIE', 'EN_COURS']).count()
        urgents = entretien_model.objects.filter(priorite='URGENTE').count()
        techniciens = technicien_model.objects.filter(actif=True).count()

        return [
            {'label': 'Ordres ouverts', 'value': format_number(ouverts)},
            {'label': 'Urgents', 'value': format_number(urgents)},
            {'label': 'Techniciens', 'value': format_number(techniciens)},
        ]

    if app_label == 'restaurant':
        sale_model = apps.get_model('restaurant', 'RestaurantSale')
        product_model = apps.get_model('restaurant', 'RestaurantProduct')
        item_model = apps.get_model('restaurant', 'RestaurantSaleItem')

        total_sales = sale_model.objects.aggregate(total=Sum('total'))['total'] or 0
        today_sales = sale_model.objects.filter(date__date=today).aggregate(total=Sum('total'))['total'] or 0
        top_product = item_model.objects.values('product__name').annotate(total=Sum('quantity')).order_by('-total', 'product__name').first()

        return [
            {'label': 'CA restaurant', 'value': format_currency(total_sales)},
            {'label': 'Aujourd\'hui', 'value': format_currency(today_sales)},
            {'label': 'Carte active', 'value': format_number(product_model.objects.filter(actif=True).count())},
            {'label': 'Produit vedette', 'value': top_product['product__name'] if top_product else '-'},
        ]

    return []


def get_ventes_dashboard_data():
    sale_model = apps.get_model('ventes', 'Sale')
    sale_item_model = apps.get_model('ventes', 'SaleItem')
    payment_model = apps.get_model('ventes', 'Payment')
    credit_note_model = apps.get_model('ventes', 'CreditNote')

    today = timezone.localdate()
    total_sales = sale_model.objects.aggregate(total=Sum('total'))['total'] or 0
    today_sales = sale_model.objects.filter(date__date=today).aggregate(total=Sum('total'))['total'] or 0
    total_payments = payment_model.objects.aggregate(total=Sum('amount'))['total'] or 0
    average_basket = sale_model.objects.aggregate(avg=Avg('total'))['avg'] or 0
    credit_notes_total = credit_note_model.objects.aggregate(total=Sum('amount'))['total'] or 0

    top_products = list(
        sale_item_model.objects.values('product__name').annotate(total=Sum('quantity')).order_by('-total', 'product__name')[:5]
    )

    return {
        'performance_labels': ['CA total', 'CA jour', 'Encaissements', 'Panier moyen', 'Avoirs'],
        'performance_values': [
            float(total_sales),
            float(today_sales),
            float(total_payments),
            float(average_basket),
            float(credit_notes_total),
        ],
        'top_product_labels': [item['product__name'] for item in top_products],
        'top_product_values': [item['total'] for item in top_products],
    }


# Personnaliser le site admin Django par défaut
old_index = admin.site.index


def custom_index(request, extra_context=None):
    """Personnaliser la page d'index avec statistiques par app."""
    
    # Récupérer les apps
    admin_app_labels = {m._meta.app_label for m in admin.site._registry.keys()}
    app_labels = [
        'inventaire', 'ventes', 'clients', 'achats',
        'comptabilite', 'tresorerie', 'codes', 'vendeurs',
        'laverie', 'entretien', 'restaurant', 'gaz', 'huile',
        'webapi', 'exports', 'auth'
    ]
    
    app_stats = []
    
    for label in app_labels:
        if label not in admin_app_labels:
            continue
        
        try:
            app_config = apps.get_app_config(label)
        except LookupError:
            continue
        
        total_in_app = 0
        models_stats = []
        
        for model in app_config.get_models():
            try:
                count = model.objects.count()
            except Exception:
                count = 0
            
            if isinstance(count, int):
                total_in_app += count
            
            model_stats = {
                'name': model._meta.verbose_name_plural.title(),
                'count': count,
                'model_name': model.__name__,
            }

            if app_config.label == 'ventes':
                model_stats.update(get_ventes_model_stats(model))

            models_stats.append(model_stats)
        
        if models_stats:
            app_stats.append({
                'label': app_config.label,
                'name': app_config.verbose_name,
                'total': total_in_app,
                'models': models_stats,
                'highlights': get_app_highlights(app_config.label),
            })
    
    extra_context = extra_context or {}
    extra_context['app_stats'] = app_stats

    # Préparer les données des graphiques
    chart_app_labels = [app['name'] for app in app_stats]
    chart_app_totals = [app['total'] for app in app_stats]

    all_model_counts = []
    for app in app_stats:
        for model in app['models']:
            all_model_counts.append({
                'name': f"{app['name']} / {model['name']}",
                'count': model['count'],
            })

    all_model_counts.sort(key=lambda x: x['count'], reverse=True)
    top_models = all_model_counts[:10]

    chart_model_labels = [m['name'] for m in top_models]
    chart_model_counts = [m['count'] for m in top_models]

    extra_context['chart_app_labels'] = chart_app_labels
    extra_context['chart_app_totals'] = chart_app_totals
    extra_context['chart_model_labels'] = chart_model_labels
    extra_context['chart_model_counts'] = chart_model_counts
    extra_context['ventes_dashboard'] = get_ventes_dashboard_data()
    return old_index(request, extra_context=extra_context)


admin.site.index = custom_index
admin.site.site_header = 'SoluVente Administration'
admin.site.site_title = 'SoluVente Admin'

