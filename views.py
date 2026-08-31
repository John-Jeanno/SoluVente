from django.shortcuts import render, redirect
from django.contrib import admin
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.apps import apps
from inventaire.models import Product, Category, Entrepot
from clients.models import Customer
from ventes.models import Sale, SaleItem
from django.utils import timezone
from datetime import timedelta
from django.db.models import Sum, Count, F, DecimalField
from decimal import Decimal

def dashboard(request):
    """Vue du tableau de bord principal avec statistiques globales."""
    
    # ========== INVENTAIRE ==========
    total_products = Product.objects.count()
    total_categories = Category.objects.count()
    total_warehouses = Entrepot.objects.count()
    low_stock_products = Product.objects.filter(stock__lt=10).count()
    total_stock_value = Product.objects.aggregate(
        total=Sum(F('stock') * F('price'), output_field=DecimalField())
    )['total'] or Decimal('0.00')
    
    # ========== VENTES ==========
    today = timezone.now().date()
    today_sales = Sale.objects.filter(
        date__date=today
    ).aggregate(total=Sum('total'))['total'] or Decimal('0.00')
    
    today_sales_count = Sale.objects.filter(date__date=today).count()
    today_items_sold = SaleItem.objects.filter(
        sale__date__date=today
    ).aggregate(total=Sum('quantity'))['total'] or 0
    
    # Changements vs hier
    yesterday = today - timedelta(days=1)
    yesterday_sales = Sale.objects.filter(
        date__date=yesterday
    ).aggregate(total=Sum('total'))['total'] or Decimal('0.00')
    
    # Calcul du pourcentage de changement
    if yesterday_sales > 0:
        sales_change = ((today_sales - yesterday_sales) / yesterday_sales * 100)
    else:
        sales_change = 0
    
    # Dernier mois
    month_ago = today - timedelta(days=30)
    monthly_sales = Sale.objects.filter(
        date__date__gte=month_ago
    ).aggregate(total=Sum('total'))['total'] or Decimal('0.00')
    
    # ========== CLIENTS ==========
    total_customers = Customer.objects.count()
    new_customers_month = Customer.objects.filter(
        id__isnull=False  # Placeholder - adjust if created_at field exists
    ).count()
    
    # ========== ACHATS ==========
    total_suppliers = 0
    try:
        from achats.models import Supplier
        total_suppliers = Supplier.objects.count()
    except:
        total_suppliers = 0
    
    # ========== CODES-BARRES ==========
    total_barcodes = 0
    try:
        from codes.models import BarcodeGeneration
        total_barcodes = BarcodeGeneration.objects.count()
    except:
        total_barcodes = 0

    # ========== STATISTIQUES PAR APPLICATION ==========
    # Seules les apps enregistrées dans l'admin sont affichées (pour éviter les erreurs de reverse).
    admin_app_labels = {m._meta.app_label for m in admin.site._registry.keys()}
    app_labels = [
        'inventaire', 'ventes', 'clients', 'achats',
        'comptabilite', 'tresorerie', 'webapi', 'codes',
        'exports', 'vendeurs', 'laverie', 'entretien', 'gaz', 'huile'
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
                count = None

            if isinstance(count, int):
                total_in_app += count

            models_stats.append({
                'name': model._meta.verbose_name_plural.title(),
                'count': count,
            })

        app_stats.append({
            'label': app_config.label,
            'name': app_config.verbose_name,
            'total': total_in_app,
            'models': models_stats,
        })

    # ========== ACTIVITÉ RÉCENTE ==========
    recent_sales = Sale.objects.all().order_by('-date')[:5]
    
    context = {
        # Inventaire
        'total_products': total_products,
        'total_categories': total_categories,
        'total_warehouses': total_warehouses,
        'low_stock_products': low_stock_products,
        'total_stock_value': total_stock_value,
        
        # Ventes
        'today_sales': today_sales,
        'today_sales_count': today_sales_count,
        'today_items_sold': today_items_sold,
        'sales_change': round(sales_change, 1),
        'monthly_sales': monthly_sales,
        
        # Clients
        'total_customers': total_customers,
        'new_customers_month': new_customers_month,
        
        # Achats
        'total_suppliers': total_suppliers,
        
        # Codes
        'total_barcodes': total_barcodes,

        # Applications
        'app_stats': app_stats,

        # Activité
        'recent_sales': recent_sales,
    }
    
    return render(request, 'dashboard.html', context)


def login_view(request):
    """Vue de connexion."""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Authentifier l'utilisateur
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Connexion réussie
            login(request, user)
            return redirect('dashboard')
        else:
            # Identifiants invalides
            messages.error(request, 'Identifiants invalides. Veuillez réessayer.')
    
    return render(request, 'login.html', {
        'page_title': 'Connexion',
        'page_subtitle': 'Connexion à l\'administration',
        'logo_emoji': '🏪',
        'button_label': 'Se connecter →',
    })


def models_dashboard(request):
    """Vue du tableau de bord des modèles avec statistiques complètes."""
    from django.contrib.auth.models import User, Group
    
    # Récupérer toutes les apps
    app_configs = apps.get_app_configs()
    
    # Icônes pour les apps
    app_icons = {
        'inventaire': '📦',
        'ventes': '🛒',
        'clients': '👥',
        'achats': '📥',
        'comptabilite': '💼',
        'tresorerie': '💰',
        'codes': '🏷️',
        'vendeurs': '👤',
        'laverie': '🚘',
        'entretien': '🔧',
        'gaz': '🔥',
        'huile': '🛢️',
        'tresorerie': '💰',
        'exports': '📤',
        'webapi': '🔌',
        'auth': '🔐',
        'admin_interface': '🎨',
    }
    
    # Couleurs pour les apps
    app_colors = {
        'inventaire': '#3b82f6',
        'ventes': '#ef4444',
        'clients': '#8b5cf6',
        'achats': '#f97316',
        'comptabilite': '#6366f1',
        'tresorerie': '#06b6d4',
        'codes': '#eab308',
        'vendeurs': '#ec4899',
        'laverie': '#14b8a6',
        'entretien': '#b45309',
        'gaz': '#f97316',
        'huile': '#eab308',
        'exports': '#10b981',
        'webapi': '#6b7280',
        'auth': '#64748b',
        'admin_interface': '#a855f7',
    }
    
    models_by_app = []
    total_models = 0
    total_records = 0
    
    for app_config in sorted(app_configs, key=lambda x: x.label):
        if app_config.label in ['django', 'sessions', 'messages', 'contenttypes', 'staticfiles', 'rest_framework', 'admin_interface', 'colorfield', 'ckeditor', 'streamfield']:
            continue
        
        models_list = []
        app_total_records = 0
        
        for model in app_config.get_models():
            try:
                count = model.objects.count()
                app_total_records += count
                total_records += count
                
                models_list.append({
                    'name': model._meta.verbose_name_plural.title(),
                    'count': count,
                    'model_name': model.__name__,
                })
            except Exception as e:
                models_list.append({
                    'name': model._meta.verbose_name_plural.title(),
                    'count': 0,
                    'model_name': model.__name__,
                    'error': True,
                })
        
        if models_list:
            total_models += len(models_list)
            models_by_app.append({
                'label': app_config.label,
                'name': app_config.verbose_name,
                'icon': app_icons.get(app_config.label, '📁'),
                'color': app_colors.get(app_config.label, '#6366f1'),
                'models': models_list,
                'total_records': app_total_records,
                'model_count': len(models_list),
            })
    
    context = {
        'models_by_app': models_by_app,
        'total_models': total_models,
        'total_records': total_records,
        'total_apps': len(models_by_app),
    }
    
    return render(request, 'models_dashboard.html', context)
