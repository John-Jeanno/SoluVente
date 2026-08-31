from collections import Counter
from decimal import Decimal, InvalidOperation
import re

from achats.models import SupplierPayment
from tresorerie.models import CashFlow
from ventes.models import Payment

from .models import BankTransaction, Entry


AUTO_PAYMENT_ENTRY_PREFIXES = ('PY-', 'PAY-')
SALE_ENTRY_REFERENCE_RE = re.compile(r'^VTE-(?P<sale_id>\d+)(?:-TVA)?$')
CASH_ACCOUNT_CODES = ('512', '531')


def _empty_source_row(source):
    return {
        'source': source,
        'amount': Decimal('0.00'),
        'count': 0,
    }


def _add_source_amount(bucket, source, amount):
    if amount is None:
        return

    try:
        amount = Decimal(amount)
    except (TypeError, ValueError, InvalidOperation):
        # Silently skip invalid decimal values (e.g., NaN, Infinity, corrupted data)
        return
    
    if amount <= 0:
        return

    row = bucket.setdefault(source, _empty_source_row(source))
    row['amount'] += amount
    row['count'] += 1


def _sorted_bucket(bucket):
    return sorted(bucket.values(), key=lambda item: (-item['amount'], item['source']))


def _payment_sale_ids_in_period(start_date, end_date):
    return set(
        Payment.objects.filter(
            sale__date__date__gte=start_date,
            sale__date__date__lte=end_date,
        ).values_list('sale_id', flat=True)
    )


def build_cash_movement_report(start_date, end_date):
    recettes_bucket = {}
    depenses_bucket = {}
    movement_count = 0

    try:
        payments = Payment.objects.filter(
            sale__date__date__gte=start_date,
            sale__date__date__lte=end_date,
        ).select_related('sale')
        # Force iteration to catch InvalidOperation early
        payments_list = list(payments)
    except InvalidOperation:
        # Corrupted data in payments table
        payments_list = []
    
    payment_sale_ids = set()
    for payment in payments_list:
        try:
            # Attempt to access payment.amount; skip if Decimal conversion fails
            _ = payment.amount
            payment_sale_ids.add(payment.sale_id)
            _add_source_amount(recettes_bucket, 'Paiements clients', payment.amount)
            movement_count += 1
        except (InvalidOperation, ValueError, TypeError):
            # Skip payments with invalid amounts
            continue

    try:
        supplier_payments = SupplierPayment.objects.filter(
            date__gte=start_date,
            date__lte=end_date,
        ).select_related('supplier_invoice__supplier')
        # Force iteration to catch InvalidOperation early
        supplier_payments_list = list(supplier_payments)
    except InvalidOperation:
        # Corrupted data in supplier payments table
        supplier_payments_list = []

    for payment in supplier_payments_list:
        try:
            _add_source_amount(depenses_bucket, 'Paiements fournisseurs', payment.amount)
            movement_count += 1
        except (InvalidOperation, ValueError, TypeError):
            # Skip supplier payments with invalid amounts
            continue

    try:
        cash_flows = CashFlow.objects.filter(
            date__gte=start_date,
            date__lte=end_date,
        ).select_related('bank_account')
        # Force iteration to catch InvalidOperation early
        cash_flows_list = list(cash_flows)
    except InvalidOperation:
        # Corrupted data in cash flows table
        cash_flows_list = []
    
    cash_flow_bank_matches = Counter()

    for flow in cash_flows_list:
        try:
            direction = 'recette' if flow.type == 'ENCAISSEMENT' else 'depense'
            key = (flow.bank_account_id, flow.date, Decimal(flow.amount), direction)
            cash_flow_bank_matches[key] += 1

            if direction == 'recette':
                _add_source_amount(recettes_bucket, 'Mouvements de trésorerie', flow.amount)
            else:
                _add_source_amount(depenses_bucket, 'Mouvements de trésorerie', flow.amount)
            movement_count += 1
        except (InvalidOperation, ValueError, TypeError):
            # Skip cashflows with invalid amounts
            continue

    try:
        bank_transactions = BankTransaction.objects.filter(
            date__gte=start_date,
            date__lte=end_date,
        ).select_related('bank_account')
        # Force iteration to catch InvalidOperation early
        bank_transactions_list = list(bank_transactions)
    except InvalidOperation:
        # Corrupted data in bank transactions table
        bank_transactions_list = []

    for transaction in bank_transactions_list:
        try:
            amount = Decimal(transaction.amount or 0)
        except (InvalidOperation, ValueError, TypeError):
            # Skip transactions with invalid amounts
            continue
            
        if amount == 0:
            continue

        direction = 'recette' if amount > 0 else 'depense'
        absolute_amount = abs(amount)
        match_key = (transaction.bank_account_id, transaction.date, absolute_amount, direction)
        if cash_flow_bank_matches[match_key] > 0:
            cash_flow_bank_matches[match_key] -= 1
            continue

        if direction == 'recette':
            _add_source_amount(recettes_bucket, 'Operations bancaires', absolute_amount)
        else:
            _add_source_amount(depenses_bucket, 'Operations bancaires', absolute_amount)
        movement_count += 1

    manual_cash_entries = Entry.objects.filter(
        date__gte=start_date,
        date__lte=end_date,
        account__code__in=CASH_ACCOUNT_CODES,
    ).select_related('journal', 'account')

    try:
        # Force iteration of queryset to catch InvalidOperation early
        manual_cash_entries_list = list(manual_cash_entries)
    except InvalidOperation:
        # Database contains corrupted decimal values; skip manual cash entries entirely
        manual_cash_entries_list = []

    for entry in manual_cash_entries_list:
        try:
            reference = entry.reference or ''
            if reference.startswith(AUTO_PAYMENT_ENTRY_PREFIXES):
                continue

            source_label = 'Ecritures comptables manuelles'
            sale_reference_match = SALE_ENTRY_REFERENCE_RE.match(reference)
            if sale_reference_match:
                sale_id = int(sale_reference_match.group('sale_id'))
                if sale_id in payment_sale_ids:
                    continue
                source_label = 'Ventes comptant sans paiement saisi'

            if entry.debit and entry.debit > 0:
                _add_source_amount(recettes_bucket, source_label, entry.debit)
                movement_count += 1
            if entry.credit and entry.credit > 0:
                _add_source_amount(depenses_bucket, source_label, entry.credit)
                movement_count += 1
        except (InvalidOperation, ValueError, TypeError):
            # Skip entries with invalid amounts
            continue

    recettes_detail = _sorted_bucket(recettes_bucket)
    depenses_detail = _sorted_bucket(depenses_bucket)
    recettes = sum((item['amount'] for item in recettes_detail), Decimal('0.00'))
    depenses = sum((item['amount'] for item in depenses_detail), Decimal('0.00'))

    return {
        'recettes': recettes,
        'depenses': depenses,
        'difference': recettes - depenses,
        'movement_count': movement_count,
        'recettes_detail': recettes_detail,
        'depenses_detail': depenses_detail,
    }


def build_monthly_cash_summary(year):
    from datetime import date, timedelta
    import calendar

    months_data = []
    for month in range(1, 13):
        month_start = date(year, month, 1)
        if month == 12:
            month_end = date(year, 12, 31)
        else:
            month_end = date(year, month + 1, 1) - timedelta(days=1)

        report = build_cash_movement_report(month_start, month_end)
        months_data.append({
            'month_num': month,
            'month_name': calendar.month_name[month],
            'recettes': report['recettes'],
            'depenses': report['depenses'],
            'difference': report['difference'],
        })

    total_recettes = sum((month['recettes'] for month in months_data), Decimal('0.00'))
    total_depenses = sum((month['depenses'] for month in months_data), Decimal('0.00'))

    return {
        'months_data': months_data,
        'total_recettes': total_recettes,
        'total_depenses': total_depenses,
        'total_difference': total_recettes - total_depenses,
    }