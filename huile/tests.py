from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import ProduitHuile, VenteHuile


class HuileModelsTests(TestCase):
	def test_sale_decrements_stock_units(self):
		produit = ProduitHuile.objects.create(
			nom='Quartz 5000',
			marque='TotalEnergies',
			type_huile='MOTEUR',
			viscosite='20W50',
			contenance_litres=Decimal('5.00'),
			stock_unites=12,
			stock_alerte=4,
			prix_achat_unitaire=Decimal('14000.00'),
			prix_vente_unitaire=Decimal('18000.00'),
		)

		VenteHuile.objects.create(
			produit=produit,
			quantite_unites=3,
			prix_unitaire=Decimal('18000.00'),
		)

		produit.refresh_from_db()
		self.assertEqual(produit.stock_unites, 9)


class HuileDashboardTests(TestCase):
	def test_dashboard_requires_login_and_renders_when_authenticated(self):
		response = self.client.get(reverse('huile:dashboard'))
		self.assertEqual(response.status_code, 302)

		user = get_user_model().objects.create_superuser(
			username='adminhuile',
			email='huile@example.com',
			password='testpass123',
		)
		self.client.force_login(user)
		response = self.client.get(reverse('huile:dashboard'))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Gestion des ventes d\'huile')

# Create your tests here.
