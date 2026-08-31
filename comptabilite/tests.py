from decimal import Decimal
from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase

from achats.models import Supplier, SupplierInvoice, SupplierPayment
from clients.models import Customer
from tresorerie.models import CashFlow
from ventes.models import Payment, Sale

from .models import Account, BankAccount, BankTransaction, Entry, Journal
from .reporting import build_cash_movement_report, build_monthly_cash_summary


class CashMovementReportingTests(TestCase):
	def setUp(self):
		self.reporting_date = date(2026, 3, 29)
		self.bank_account = BankAccount.objects.create(
			name='Compte principal',
			bank_name='CBAO',
			iban='SN00TEST0000000000000000000',
		)
		self.manual_journal = Journal.objects.create(code='OD', name='Operations diverses')

		for code, name, account_type in [
			('411', 'Clients', 'ACTIF'),
			('401', 'Fournisseurs', 'PASSIF'),
			('512', 'Banque', 'ACTIF'),
			('531', 'Caisse', 'ACTIF'),
			('707', 'Ventes', 'PRODUIT'),
			('606', 'Achats', 'CHARGE'),
			('445', 'TVA collectee', 'PASSIF'),
			('441', 'TVA deductible', 'ACTIF'),
		]:
			Account.objects.create(code=code, name=name, type=account_type)

		self.customer = Customer.objects.create(
			name='Client test',
			email='client@example.com',
			phone='770000000',
		)

	def test_report_consolidates_all_primary_sources_without_cashflow_bank_duplicates(self):
		sale = Sale.objects.create(
			customer=self.customer,
			total=Decimal('100.00'),
			status='CLOTUREE',
		)
		Payment.objects.create(sale=sale, method='CB', amount=Decimal('100.00'))

		supplier = Supplier.objects.create(name='Fournisseur test')
		invoice = SupplierInvoice.objects.create(
			supplier=supplier,
			number='FACT-TEST-001',
			amount_ht=Decimal('40.00'),
			vat_rate=Decimal('0.00'),
			status='pending',
		)
		SupplierPayment.objects.create(
			supplier_invoice=invoice,
			method='VIR',
			amount=Decimal('40.00'),
			reference='VIR-001',
		)

		CashFlow.objects.create(
			type='ENCAISSEMENT',
			amount=Decimal('25.00'),
			date=self.reporting_date,
			description='Encaissement manuel',
			bank_account=self.bank_account,
			reference='CF-IN-001',
		)
		CashFlow.objects.create(
			type='DECAISSEMENT',
			amount=Decimal('10.00'),
			date=self.reporting_date,
			description='Decaissement manuel',
			bank_account=self.bank_account,
			reference='CF-OUT-001',
		)

		BankTransaction.objects.create(
			bank_account=self.bank_account,
			date=self.reporting_date,
			description='Encaissement manuel',
			amount=Decimal('25.00'),
		)
		BankTransaction.objects.create(
			bank_account=self.bank_account,
			date=self.reporting_date,
			description='Virement entrant',
			amount=Decimal('15.00'),
		)
		BankTransaction.objects.create(
			bank_account=self.bank_account,
			date=self.reporting_date,
			description='Frais bancaires',
			amount=Decimal('-5.00'),
		)

		Entry.objects.create(
			journal=self.manual_journal,
			date=self.reporting_date,
			reference='MAN-001',
			account=Account.objects.get(code='512'),
			label='Depot manuel',
			debit=Decimal('12.00'),
			credit=Decimal('0.00'),
		)
		Entry.objects.create(
			journal=self.manual_journal,
			date=self.reporting_date,
			reference='MAN-002',
			account=Account.objects.get(code='531'),
			label='Sortie manuelle',
			debit=Decimal('0.00'),
			credit=Decimal('7.00'),
		)

		report = build_cash_movement_report(self.reporting_date, self.reporting_date)

		self.assertEqual(report['recettes'], Decimal('152.00'))
		self.assertEqual(report['depenses'], Decimal('62.00'))
		self.assertEqual(report['difference'], Decimal('90.00'))

		recettes = {item['source']: item['amount'] for item in report['recettes_detail']}
		depenses = {item['source']: item['amount'] for item in report['depenses_detail']}

		self.assertEqual(recettes['Paiements clients'], Decimal('100.00'))
		self.assertEqual(recettes['Mouvements de trésorerie'], Decimal('25.00'))
		self.assertEqual(recettes['Operations bancaires'], Decimal('15.00'))
		self.assertEqual(recettes['Ecritures comptables manuelles'], Decimal('12.00'))
		self.assertEqual(depenses['Paiements fournisseurs'], Decimal('40.00'))
		self.assertEqual(depenses['Mouvements de trésorerie'], Decimal('10.00'))
		self.assertEqual(depenses['Operations bancaires'], Decimal('5.00'))
		self.assertEqual(depenses['Ecritures comptables manuelles'], Decimal('7.00'))

	def test_cash_sale_without_payment_is_counted_once_from_accounting_fallback(self):
		sale = Sale.objects.create(
			customer=None,
			total=Decimal('100.00'),
			status='CLOTUREE',
		)

		report = build_cash_movement_report(sale.date.date(), sale.date.date())

		self.assertEqual(report['recettes'], Decimal('118.00'))
		self.assertEqual(report['depenses'], Decimal('0.00'))
		self.assertEqual(report['recettes_detail'][0]['source'], 'Ventes comptant sans paiement saisi')

	def test_cash_sale_with_payment_does_not_double_count_sale_entries(self):
		sale = Sale.objects.create(
			customer=None,
			total=Decimal('100.00'),
			status='CLOTUREE',
		)
		Payment.objects.create(sale=sale, method='ESP', amount=Decimal('100.00'))

		report = build_cash_movement_report(sale.date.date(), sale.date.date())

		self.assertEqual(report['recettes'], Decimal('100.00'))
		self.assertEqual(report['depenses'], Decimal('0.00'))
		self.assertEqual(report['recettes_detail'][0]['source'], 'Paiements clients')

	def test_monthly_summary_uses_same_consolidated_logic(self):
		sale = Sale.objects.create(
			customer=self.customer,
			total=Decimal('80.00'),
			status='CLOTUREE',
		)
		Payment.objects.create(sale=sale, method='CB', amount=Decimal('80.00'))

		summary = build_monthly_cash_summary(sale.date.year)
		march = next(item for item in summary['months_data'] if item['month_num'] == sale.date.month)

		self.assertEqual(march['recettes'], Decimal('80.00'))
		self.assertEqual(summary['total_recettes'], Decimal('80.00'))
		self.assertEqual(summary['total_depenses'], Decimal('0.00'))
