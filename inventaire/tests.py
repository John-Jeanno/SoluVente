from decimal import Decimal

from django.contrib import admin
from django.test import TestCase

from .forms import ProductAdminForm
from .models import Category, Product


class ProductPricingTests(TestCase):
	def setUp(self):
		self.category = Category.objects.create(name='Épicerie')

	def test_legacy_price_populates_sale_price(self):
		product = Product.objects.create(
			name='Sucre',
			barcode='S001',
			category=self.category,
			price=Decimal('1500.00'),
			stock_minimum=2,
		)

		self.assertEqual(product.sale_price, Decimal('1500.00'))
		self.assertIsNone(product.purchase_price)

	def test_sale_price_updates_legacy_price_and_profit(self):
		product = Product(
			name='Riz',
			barcode='R001',
			category=self.category,
			purchase_price=Decimal('2400.00'),
			sale_price=Decimal('3000.00'),
			stock_minimum=3,
		)

		product.save()

		self.assertEqual(product.price, Decimal('3000.00'))
		self.assertEqual(product.unit_profit, Decimal('600.00'))
		self.assertEqual(product.profit_rate, Decimal('25'))

	def test_admin_form_uses_new_pricing_fields(self):
		form = ProductAdminForm()

		self.assertEqual(form.fields['purchase_price'].label, "Prix d'achat")
		self.assertEqual(form.fields['sale_price'].label, 'Prix de vente')
		self.assertTrue(form.fields['sale_price'].required)

	def test_profit_display_renders_for_product_with_purchase_price(self):
		product = Product.objects.create(
			name='Huile',
			barcode='H001',
			category=self.category,
			purchase_price=Decimal('1200.00'),
			sale_price=Decimal('1500.00'),
			stock_minimum=1,
		)

		product_admin = admin.site._registry[Product]
		rendered = product_admin.profit_display(product)

		self.assertIn('300.00', str(rendered))
