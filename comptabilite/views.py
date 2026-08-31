"""
Vues pour les rapports comptables (résultats, flux de trésorerie, etc.)
Filtrables par période (date)
"""

from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum
from decimal import Decimal
from datetime import datetime, timedelta
from .models import Entry, Account
from .reporting import build_cash_movement_report, build_monthly_cash_summary


@staff_member_required
def accounting_results(request):
    """
    Rapport comptable : Résultats par période
    - Montant encaissé (Recettes)
    - Montant décaissé (Dépenses)
    - Différence (Solde)
    """
    
    # Récupérer les paramètres de filtrage
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')
    period_type = request.GET.get('period_type', 'custom')  # custom, daily, weekly, monthly, yearly
    
    today = datetime.now().date()
    
    # Définir les dates par défaut selon le type de période
    if period_type == 'daily':
        start_date = today
        end_date = today
    elif period_type == 'weekly':
        start_date = today - timedelta(days=today.weekday())
        end_date = start_date + timedelta(days=6)
    elif period_type == 'monthly':
        start_date = today.replace(day=1)
        end_date = today
    elif period_type == 'yearly':
        start_date = today.replace(month=1, day=1)
        end_date = today
    else:  # custom
        # Utiliser les dates du formulaire ou par défaut le mois courant
        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            except:
                start_date = today.replace(day=1)
        else:
            start_date = today.replace(day=1)
        
        if end_date_str:
            try:
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            except:
                end_date = today
        else:
            end_date = today
    
    cash_report = build_cash_movement_report(start_date, end_date)
    recettes = cash_report['recettes']
    depenses = cash_report['depenses']
    difference = cash_report['difference']
    recettes_detail = cash_report['recettes_detail']
    depenses_detail = cash_report['depenses_detail']
    
    # Statistiques complémentaires
    total_entries = Entry.objects.filter(
        date__gte=start_date,
        date__lte=end_date
    ).count()
    
    # Solde par compte principal
    comptes_soldes = []
    comptes_cles = Account.objects.filter(code__in=['411', '401', '512', '531', '707', '606'])
    for compte in comptes_cles:
        debits = Entry.objects.filter(
            date__gte=start_date,
            date__lte=end_date,
            account=compte
        ).aggregate(total=Sum('debit'))['total'] or Decimal('0')
        
        credits = Entry.objects.filter(
            date__gte=start_date,
            date__lte=end_date,
            account=compte
        ).aggregate(total=Sum('credit'))['total'] or Decimal('0')
        
        solde = debits - credits
        
        if debits > 0 or credits > 0:
            comptes_soldes.append({
                'code': compte.code,
                'name': compte.name,
                'debits': debits,
                'credits': credits,
                'balance': solde
            })
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'period_type': period_type,
        'recettes': recettes,
        'depenses': depenses,
        'difference': difference,
        'movement_count': cash_report['movement_count'],
        'total_entries': total_entries,
        'recettes_detail': recettes_detail,
        'depenses_detail': depenses_detail,
        'comptes_soldes': comptes_soldes,
        'today': today,
    }
    
    return render(request, 'comptabilite/accounting_results.html', context)


@staff_member_required(login_url='/admin/login/')
def accounting_monthly_summary(request):
    """
    Résumé comptable par mois : tendances récentes
    """
    year = request.GET.get('year', str(datetime.now().year))
    try:
        year = int(year)
    except:
        year = datetime.now().year
    
    summary = build_monthly_cash_summary(year)
    months_data = summary['months_data']
    total_recettes = summary['total_recettes']
    total_depenses = summary['total_depenses']
    total_difference = summary['total_difference']
    
    available_years = list(range(datetime.now().year - 5, datetime.now().year + 2))
    
    context = {
        'year': year,
        'available_years': available_years,
        'months_data': months_data,
        'total_recettes': total_recettes,
        'total_depenses': total_depenses,
        'total_difference': total_difference,
    }
    
    return render(request, 'comptabilite/accounting_monthly_summary.html', context)
