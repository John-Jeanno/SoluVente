from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.contrib.auth.hashers import identify_hasher
from decimal import Decimal
from datetime import timedelta

from .models import Vendeur, CaisseSession, VentesVendeur
from ventes.models import Sale


@require_http_methods(["GET", "POST"])
def vendeur_login(request):
    """Login pour les vendeurs (accès POS)."""
    host = request.get_host().lower()
    if 'localhost' in host or host.startswith('127.0.0.1'):
        production_base = getattr(settings, 'PRODUCTION_SITE_URL', 'https://5szq.l.time4vps.cloud').rstrip('/')
        return redirect(f"{production_base}/vendeur/login/")
    
    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        
        # Chercher le vendeur
        try:
            vendeur = Vendeur.objects.get(username=username)

            authenticated = vendeur.check_password(password)

            if authenticated and vendeur.is_active():
                # Upgrade transparent des anciens formats de mot de passe.
                try:
                    identify_hasher(vendeur.password_hash)
                except Exception:
                    vendeur.set_password(password)
                    vendeur.save(update_fields=['password_hash', 'updated_at'])

                # Stocker dans la session
                request.session['vendeur_id'] = vendeur.id
                request.session['vendeur_name'] = vendeur.full_name
                return redirect('vendeur_dashboard')
            else:
                messages.error(request, 'Identifiant ou mot de passe incorrect')
        except Vendeur.DoesNotExist:
            messages.error(request, 'Vendeur non trouvé')
    
    return render(request, 'vendeurs/login_standalone.html')


@require_http_methods(["GET"])
def vendeur_logout(request):
    """Déconnexion du vendeur."""
    if 'vendeur_id' in request.session:
        del request.session['vendeur_id']
        del request.session['vendeur_name']
    messages.success(request, 'Déconnexion réussie')
    return redirect('vendeur_login')


def get_vendeur_from_session(request):
    """Récupère le vendeur depuis la session."""
    vendeur_id = request.session.get('vendeur_id')
    if vendeur_id:
        try:
            return Vendeur.objects.get(id=vendeur_id)
        except Vendeur.DoesNotExist:
            del request.session['vendeur_id']
    return None


def vendeur_required(view_func):
    """Décorateur pour vérifier si un vendeur est connecté."""
    def wrapper(request, *args, **kwargs):
        vendeur = get_vendeur_from_session(request)
        if not vendeur:
            return redirect('vendeur_login')
        request.vendeur = vendeur
        return view_func(request, *args, **kwargs)
    return wrapper


@vendeur_required
def vendeur_dashboard(request):
    """Dashboard du vendeur avec ses statistiques."""
    vendeur = request.vendeur
    
    # Statistiques du jour
    today = timezone.now().date()
    today_sales = VentesVendeur.objects.filter(
        vendeur=vendeur,
        date__date=today
    ).aggregate(
        total=Sum('montant'),
        count=Count('id'),
        articles=Sum('nombre_articles')
    )
    
    # Statistiques de la semaine
    week_ago = today - timedelta(days=7)
    week_sales = VentesVendeur.objects.filter(
        vendeur=vendeur,
        date__date__gte=week_ago
    ).aggregate(total=Sum('montant'))
    
    # Statistiques du mois
    month_ago = today - timedelta(days=30)
    month_sales = VentesVendeur.objects.filter(
        vendeur=vendeur,
        date__date__gte=month_ago
    ).aggregate(total=Sum('montant'))
    
    # Session de caisse actuelle
    caisse_active = CaisseSession.objects.filter(
        vendeur=vendeur,
        statut='ouverte'
    ).first()
    
    # Dernières ventes (depuis la table Sale liée au vendeur)
    recent_sales = Sale.objects.filter(vendeur=vendeur).order_by('-date')[:10]
    
    context = {
        'vendeur': vendeur,
        'today_sales': today_sales['total'] or Decimal('0.00'),
        'today_count': today_sales['count'] or 0,
        'today_articles': today_sales['articles'] or 0,
        'week_sales': week_sales['total'] or Decimal('0.00'),
        'month_sales': month_sales['total'] or Decimal('0.00'),
        'caisse_active': caisse_active,
        'recent_sales': recent_sales,
    }
    
    return render(request, 'vendeurs/dashboard.html', context)


@vendeur_required
def caisse_ouverture(request):
    """Pour ouvrir une session de caisse."""
    vendeur = request.vendeur
    
    # Vérifier s'il y a déjà une caisse ouverte
    caisse_active = CaisseSession.objects.filter(
        vendeur=vendeur,
        statut='ouverte'
    ).first()
    
    if caisse_active:
        messages.warning(request, 'Une caisse est déjà ouverte')
        return redirect('vendeur_dashboard')
    
    if request.method == 'POST':
        montant = request.POST.get('montant', '0.00')
        notes = request.POST.get('notes', '')
        
        try:
            montant = Decimal(montant)
            caisse = CaisseSession.objects.create(
                vendeur=vendeur,
                montant_ouverture=montant,
                notes_ouverture=notes,
                statut='ouverte'
            )
            messages.success(request, f'Caisse ouverte avec {montant} FCFA')
            return redirect('vendeur_dashboard')
        except:
            messages.error(request, 'Montant invalide')
    
    context = {'vendeur': vendeur}
    return render(request, 'vendeurs/caisse_ouverture.html', context)


@vendeur_required
def rapport_caisse(request):
    """Affiche un rapport détaillé de la session de caisse."""
    vendeur = request.vendeur
    
    caisse = CaisseSession.objects.filter(
        vendeur=vendeur,
        statut='ouverte'
    ).first()
    
    if not caisse:
        messages.error(request, 'Aucune caisse ouverte')
        return redirect('vendeur_dashboard')
    
    # Calcul des statistiques
    ventes = VentesVendeur.objects.filter(
        caisse_session=caisse
    )
    
    montant_encaissé = ventes.aggregate(total=Sum('montant'))['total'] or Decimal('0.00')
    montant_total = caisse.montant_ouverture + montant_encaissé
    
    # Statistiques par moyen de paiement
    paiements = ventes.values('moyen_paiement').annotate(
        total=Sum('montant'),
        count=Count('id')
    )
    
    context = {
        'vendeur': vendeur,
        'caisse': caisse,
        'ventes': ventes,
        'montant_encaissé': montant_encaissé,
        'montant_total': montant_total,
        'montant_attendu': montant_total,
        'paiements': paiements,
        'nombre_ventes': ventes.count(),
        'auto_print': request.GET.get('print') == '1',
    }
    
    return render(request, 'vendeurs/rapport_caisse.html', context)


@vendeur_required
def caisse_clôture(request):
    """Pour clôturer la session de caisse."""
    vendeur = request.vendeur
    
    caisse = CaisseSession.objects.filter(
        vendeur=vendeur,
        statut='ouverte'
    ).first()
    
    if not caisse:
        messages.error(request, 'Aucune caisse ouverte')
        return redirect('vendeur_dashboard')
    
    if request.method == 'POST':
        montant_clôture = request.POST.get('montant_clôture', '0.00')
        notes = request.POST.get('notes', '')
        
        try:
            montant_clôture = Decimal(montant_clôture)
            
            caisse.montant_clôture = montant_clôture
            caisse.timestamp_clôture = timezone.now()
            caisse.notes_clôture = notes
            caisse.statut = 'clôturée'
            caisse.save()
            
            messages.success(request, 'Caisse clôturée avec succès')
            return redirect('vendeur_dashboard')
        except:
            messages.error(request, 'Montant invalide')
    
    # Pré-remplir avec les montants
    ventes = VentesVendeur.objects.filter(caisse_session=caisse)
    montant_encaissé = ventes.aggregate(total=Sum('montant'))['total'] or Decimal('0.00')
    montant_attendu = caisse.montant_ouverture + montant_encaissé
    
    context = {
        'vendeur': vendeur,
        'caisse': caisse,
        'montant_attendu': montant_attendu,
        'montant_encaissé': montant_encaissé,
    }
    
    return render(request, 'vendeurs/caisse_clôture.html', context)


@vendeur_required
def historique_ventes(request):
    """Affiche l'historique des ventes du vendeur."""
    vendeur = request.vendeur
    
    # Filtres
    jours = request.GET.get('jours', '30')
    try:
        jours = int(jours)
    except:
        jours = 30
    
    date_depuis = timezone.now().date() - timedelta(days=jours)
    
    ventes = VentesVendeur.objects.filter(
        vendeur=vendeur,
        date__date__gte=date_depuis
    ).order_by('-date')
    
    # Statistiques
    stats = ventes.aggregate(
        total=Sum('montant'),
        count=Count('id'),
        articles=Sum('nombre_articles')
    )
    
    context = {
        'vendeur': vendeur,
        'ventes': ventes,
        'jours': jours,
        'montant_total': stats['total'] or Decimal('0.00'),
        'nombre_ventes': stats['count'] or 0,
        'nombre_articles': stats['articles'] or 0,
    }
    
    return render(request, 'vendeurs/historique_ventes.html', context)
