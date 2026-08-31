from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import FormatBouteilleGaz, VenteGaz


class GazModelsTests(TestCase):
	def test_sale_decrements_full_stock_and_increments_empty_stock_for_recharge(self):
		format_item = FormatBouteilleGaz.objects.create(
			nom='Bouteille Butane 6 kg',
			type_gaz='BUTANE',
			capacite_kg=Decimal('6.00'),
			stock_plein=10,
			stock_vide=2,
			stock_alerte=3,
			prix_recharge=Decimal('5500.00'),
			prix_bouteille_pleine=Decimal('18000.00'),
		)

		VenteGaz.objects.create(
			format_bouteille=format_item,
			type_operation='RECHARGE',
			quantite_bouteilles=2,
			prix_unitaire=Decimal('5500.00'),
		)

		format_item.refresh_from_db()
		self.assertEqual(format_item.stock_plein, 8)
		self.assertEqual(format_item.stock_vide, 4)


class GazDashboardTests(TestCase):
	def test_dashboard_requires_login_and_renders_when_authenticated(self):
		response = self.client.get(reverse('gaz:dashboard'))
		self.assertEqual(response.status_code, 302)

		user = get_user_model().objects.create_superuser(
			username='admingaz',
			email='gaz@example.com',
			password='testpass123',
		)
		self.client.force_login(user)
		response = self.client.get(reverse('gaz:dashboard'))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Gestion des ventes de gaz')

# Create your tests here.
