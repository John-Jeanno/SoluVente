from decimal import Decimal

from django.test import Client, TestCase
from django.urls import reverse

from .models import CaisseSession, Vendeur


class VendeurCashFlowTests(TestCase):
	def setUp(self):
		self.client = Client()
		self.vendeur = Vendeur.objects.create(
			firstname='Test',
			lastname='Vendeur',
			email='vendeur@example.com',
			phone='770000099',
			username='vendeur_test',
			password_hash='x',
			statut='actif',
		)

	def login_vendeur(self):
		session = self.client.session
		session['vendeur_id'] = self.vendeur.id
		session['vendeur_name'] = self.vendeur.full_name
		session.save()

	def test_open_cash_post_redirects_to_dashboard(self):
		self.login_vendeur()

		response = self.client.post(
			reverse('caisse_ouverture'),
			{'montant': '5000.00', 'notes': 'Fond initial'},
		)

		self.assertRedirects(response, reverse('vendeur_dashboard'))
		self.assertEqual(CaisseSession.objects.filter(vendeur=self.vendeur).count(), 1)

		caisse = CaisseSession.objects.get(vendeur=self.vendeur)
		self.assertEqual(caisse.montant_ouverture, Decimal('5000.00'))
		self.assertEqual(caisse.statut, 'ouverte')

	def test_dashboard_shows_open_cash_action_when_no_session_is_active(self):
		self.login_vendeur()

		response = self.client.get(reverse('vendeur_dashboard'))

		self.assertContains(response, 'Ouvrir une caisse')
		self.assertContains(response, reverse('caisse_ouverture'))
		self.assertNotContains(response, 'Aller à la caisse')

	def test_dashboard_shows_go_to_cash_button_when_session_is_active(self):
		self.login_vendeur()
		CaisseSession.objects.create(
			vendeur=self.vendeur,
			montant_ouverture=Decimal('5000.00'),
			statut='ouverte',
		)

		response = self.client.get(reverse('vendeur_dashboard'))

		self.assertContains(response, 'Aller à la caisse')
		self.assertContains(response, reverse('ventes:pos'))

	def test_pos_without_open_cash_links_back_to_vendor_dashboard(self):
		self.login_vendeur()

		response = self.client.get(reverse('ventes:pos'))

		self.assertContains(response, reverse('vendeur_dashboard'))
		self.assertNotContains(response, reverse('caisse_ouverture'))
