from django.shortcuts import render
from django.db.models import Sum
from decimal import Decimal
from datetime import datetime, timedelta
from .models import CashFlow, BankReconciliation, TreasuryForecast
from comptabilite.models import BankAccount, BankTransaction


def treasury_dashboard(request):
    """Tableau de bord trésorerie - Suivi encaissements/décaissements et rapprochements"""
    
    # Sélection du compte bancaire
    bank_accounts = BankAccount.objects.all()
    selected_bank = request.GET.get('bank_id')
    if selected_bank:
        bank = BankAccount.objects.get(id=selected_bank)
    else:
        bank = bank_accounts.first()
    
    # 1. MOUVEMENTS DE TRESORERIE
    cash_flows = CashFlow.objects.filter(bank_account=bank) if bank else CashFlow.objects.all()
    
    # Encaissements et décaissements du mois
    today = datetime.now()
    month_start = today.replace(day=1)
    
    inflows_month = CashFlow.objects.filter(
        type="ENCAISSEMENT", 
        bank_account=bank,
        date__gte=month_start
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
    
    outflows_month = CashFlow.objects.filter(
        type="DECAISSEMENT", 
        bank_account=bank,
        date__gte=month_start
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0')
    
    # 2. SOLDE BANCAIRE ACTUEL
    bank_transactions = BankTransaction.objects.filter(bank_account=bank)
    current_balance = bank_transactions.aggregate(
        Sum('amount')
    )['amount__sum'] or Decimal('0')
    
    # 3. RAPPROCHEMENT BANCAIRE RECENT
    latest_reconciliation = BankReconciliation.objects.filter(bank_account=bank).order_by('-statement_date').first()
    
    # 4. PRÉVISIONS TRÉSORERIE
    current_month = today.month
    current_year = today.year
    forecasts = TreasuryForecast.objects.filter(
        bank_account=bank,
        period_year=current_year
    ).order_by('period_month')
    
    next_months = []
    for i in range(1, 7):  # 6 prochains mois
        month = (current_month + i - 1) % 12 + 1
        year = current_year + (current_month + i - 1) // 12
        forecast = forecasts.filter(period_month=month, period_year=year).first()
        next_months.append({
            'year': year,
            'month': month,
            'month_name': ['', 'Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Jun', 'Jul', 'Aoû', 'Sep', 'Oct', 'Nov', 'Déc'][month],
            'forecast': forecast
        })
    
    # 5. LAST 30 DAYS CASH FLOW
    last_30_days = today - timedelta(days=30)
    recent_flows = CashFlow.objects.filter(
        bank_account=bank,
        date__gte=last_30_days
    ).order_by('-date')[:10]
    
    context = {
        'bank_accounts': bank_accounts,
        'selected_bank': bank,
        'inflows_month': inflows_month,
        'outflows_month': outflows_month,
        'net_cash_flow': inflows_month - outflows_month,
        'current_balance': current_balance,
        'latest_reconciliation': latest_reconciliation,
        'next_months': next_months,
        'recent_flows': recent_flows,
    }
    
    return render(request, 'tresorerie/tableau_bord_tresorerie.html', context)


def treasury_period_report(request):
    """Rapport par période (recettes, dépenses, différence)"""
    
    # Sélection du compte bancaire et de la période
    bank_accounts = BankAccount.objects.all()
    selected_bank = request.GET.get('bank_id')
    selected_year = request.GET.get('year', str(datetime.now().year))
    
    if selected_bank:
        bank = BankAccount.objects.get(id=selected_bank)
    else:
        bank = bank_accounts.first()
    
    try:
        selected_year = int(selected_year)
    except:
        selected_year = datetime.now().year
    
    # Récupérer tous les mouvements de l'année sélectionnée
    cash_flows = CashFlow.objects.filter(
        bank_account=bank,
        date__year=selected_year
    ).order_by('date')
    
    # Grouper par mois et calculer les totaux
    months_data = {}
    months_order = ['', 'Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin', 
                    'Juillet', 'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre']
    
    for i in range(1, 13):
        months_data[i] = {
            'month_num': i,
            'month_name': months_order[i],
            'inflows': Decimal('0'),
            'outflows': Decimal('0'),
            'difference': Decimal('0'),
            'operations': []
        }
    
    # Remplir avec les données réelles
    for flow in cash_flows:
        month = flow.date.month
        months_data[month]['operations'].append(flow)
        if flow.type == "ENCAISSEMENT":
            months_data[month]['inflows'] += flow.amount
        else:
            months_data[month]['outflows'] += flow.amount
    
    # Calculer les différences et les cumuls
    cumulative = Decimal('0')
    total_inflows = Decimal('0')
    total_outflows = Decimal('0')
    
    for month_num in months_data:
        month_data = months_data[month_num]
        month_data['difference'] = month_data['inflows'] - month_data['outflows']
        cumulative += month_data['difference']
        month_data['cumulative'] = cumulative
        total_inflows += month_data['inflows']
        total_outflows += month_data['outflows']
    
    # Options d'années disponibles (5 dernières + courante + 5 futures)
    current_year = datetime.now().year
    available_years = list(range(current_year - 5, current_year + 6))
    
    context = {
        'bank_accounts': bank_accounts,
        'selected_bank': bank,
        'selected_year': selected_year,
        'available_years': available_years,
        'months_data': [months_data[i] for i in range(1, 13)],
        'total_inflows': total_inflows,
        'total_outflows': total_outflows,
        'total_difference': total_inflows - total_outflows,
    }
    
    return render(request, 'tresorerie/rapport_periode_tresorerie.html', context)


def reconciliation_list(request):
    """Liste des rapprochements bancaires"""
    reconciliations = BankReconciliation.objects.all().order_by('-statement_date')
    
    context = {
        'reconciliations': reconciliations,
    }
    return render(request, 'tresorerie/liste_rapprochements.html', context)
