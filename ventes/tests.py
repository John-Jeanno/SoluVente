from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from clients.models import Customer
from inventaire.models import Category, Entrepot, Product, Stock
from vendeurs.models import CaisseSession, Vendeur

from .models import Payment, Sale, SaleItem


class VentesAdminTests(TestCase):
	def setUp(self):
		user_model = get_user_model()
		self.admin_user = user_model.objects.create_superuser(
			username='admin',
			email='admin@example.com',
			password='adminpass123',
		)
		self.client.force_login(self.admin_user)

		category = Category.objects.create(name='Boissons')
		top_product = Product.objects.create(
			name='Jus Mangue',
			category=category,
			price=Decimal('1500.00'),
			barcode='100001',
		)
		second_product = Product.objects.create(
			name='Eau Minerale',
			category=category,
			price=Decimal('500.00'),
			barcode='100002',
		)
		customer = Customer.objects.create(
			name='Client Test',
			email='client@example.com',
			phone='770000000',
		)

		sale = Sale.objects.create(
			customer=customer,
			total=Decimal('6000.00'),
			status='FERMEE',
		)
		SaleItem.objects.create(sale=sale, product=top_product, quantity=3, price=Decimal('1500.00'))
		SaleItem.objects.create(sale=sale, product=second_product, quantity=1, price=Decimal('500.00'))
		Payment.objects.create(sale=sale, method='ESP', amount=Decimal('6000.00'))

		self.top_product = top_product

	def test_invoice_admin_accepts_top_product_filter(self):
		response = self.client.get(reverse('admin:ventes_invoice_changelist'), {'top_product': self.top_product.pk})

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Jus Mangue')

	def test_admin_home_displays_sales_statistics(self):
		response = self.client.get(reverse('admin:index'))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'CA total')
		self.assertContains(response, 'Produit vedette')
		self.assertContains(response, 'Jus Mangue')


class PosStockMinimumGuardTests(TestCase):
	def setUp(self):
		self.category = Category.objects.create(name='Epicerie')
		self.entrepot = Entrepot.objects.create(name='Depot principal')
		self.product = Product.objects.create(
			name='Sucre 1kg',
			category=self.category,
			price=Decimal('1000.00'),
			stock_minimum=5,
		)
		self.stock = Stock.objects.create(
			product=self.product,
			entrepot=self.entrepot,
			rayon=None,
			quantite=5,
		)

		self.vendeur = Vendeur.objects.create(
			firstname='Moussa',
			lastname='Diop',
			email='moussa.pos@example.com',
			username='moussa-pos',
			password_hash='temp',
		)
		self.vendeur.set_password('vendeur123')
		self.vendeur.save(update_fields=['password_hash'])
		self.caisse = CaisseSession.objects.create(
			vendeur=self.vendeur,
			montant_ouverture=Decimal('5000.00'),
			statut='ouverte',
		)

		session = self.client.session
		session['vendeur_id'] = self.vendeur.id
		session['vendeur_name'] = self.vendeur.full_name
		session.save()

	def test_pos_blocks_add_when_stock_is_at_minimum(self):
		response = self.client.post(
			reverse('ventes:pos'),
			{'action': 'add', 'product_id': str(self.product.id), 'quantity': '1'},
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Vente bloquée')
		self.assertEqual(self.client.session.get('pos_cart', {}), {})

	def test_pos_blocks_checkout_if_stock_reaches_minimum_before_validation(self):
		self.stock.quantite = 6
		self.stock.save(update_fields=['quantite'])

		self.client.post(
			reverse('ventes:pos'),
			{'action': 'add', 'product_id': str(self.product.id), 'quantity': '1'},
		)

		self.stock.quantite = 5
		self.stock.save(update_fields=['quantite'])

		response = self.client.post(
			reverse('ventes:pos'),
			{'action': 'checkout', 'payment_method': 'ESP', 'payment_amount': '1000'},
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Vente bloquée')
		self.assertEqual(Sale.objects.count(), 0)
