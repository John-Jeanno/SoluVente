from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from vendeurs.models import Vendeur

from .models import Citerne, Pompe, PompeAffectation, TypeCarburant, VenteCarburant


class CarburantAssignmentTests(TestCase):
	def setUp(self):
		self.user = get_user_model().objects.create_user(
			username="carburant-admin",
			password="StrongPassword123!",
		)
		self.client = Client()
		self.client.force_login(self.user)
		self.vendeur = Vendeur.objects.create(
			firstname="Moussa",
			lastname="Ba",
			email="moussa.ba@example.com",
			username="mba",
			password_hash="temporary",
			statut="actif",
		)
		self.vendeur.set_password("Password123!")
		self.vendeur.save()
		self.citerne = Citerne.objects.create(
			nom="Citerne Super",
			type_carburant=TypeCarburant.SUPER,
			capacite_litres=Decimal("10000.00"),
			stock_actuel_litres=Decimal("5000.00"),
		)
		self.pompe = Pompe.objects.create(nom="Pompe 1", citerne=self.citerne)

	def test_dashboard_can_assign_pump_to_pompiste(self):
		response = self.client.post(
			reverse("carburant:dashboard"),
			{
				"action": "assigner_pompiste",
				"pompe_id": self.pompe.pk,
				"pompiste_id": self.vendeur.pk,
				"start_time": "2026-03-31T08:15",
			},
		)

		self.assertEqual(response.status_code, 200)
		affectation = PompeAffectation.objects.get(pompe=self.pompe)
		self.assertEqual(affectation.pompiste, self.vendeur)
		self.assertIsNone(affectation.end_time)

	def test_pos_assigns_sale_to_active_pump_assignment(self):
		affectation = PompeAffectation.objects.create(
			pompe=self.pompe,
			pompiste=self.vendeur,
			start_time=timezone.now() - timedelta(hours=1),
		)
		session = self.client.session
		session["vendeur_id"] = self.vendeur.pk
		session.save()

		response = self.client.post(
			reverse("carburant:pos"),
			{
				"action": "vente",
				"pompe_id": self.pompe.pk,
				"litres": "25",
				"prix_unitaire": "990",
				"mode_paiement": "ESP",
			},
		)

		self.assertEqual(response.status_code, 200)
		vente = VenteCarburant.objects.get()
		self.assertEqual(vente.affectation, affectation)
		self.assertEqual(vente.vendeur, self.vendeur)

	def test_rapport_pompistes_displays_period_sales(self):
		affectation = PompeAffectation.objects.create(
			pompe=self.pompe,
			pompiste=self.vendeur,
			start_time=timezone.now() - timedelta(days=1),
		)
		VenteCarburant.objects.create(
			pompe=self.pompe,
			affectation=affectation,
			vendeur=self.vendeur,
			litres_vendus=Decimal("30.000"),
			prix_unitaire=Decimal("1000.00"),
		)

		response = self.client.get(reverse("carburant:rapport_pompistes"))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "Performance des pompistes")
		self.assertContains(response, self.vendeur.full_name)
		self.assertContains(response, "30,000")

	def test_dashboard_can_close_assignment(self):
		affectation = PompeAffectation.objects.create(
			pompe=self.pompe,
			pompiste=self.vendeur,
			start_time=timezone.now() - timedelta(hours=3),
		)

		response = self.client.post(
			reverse("carburant:dashboard"),
			{
				"action": "cloturer_affectation",
				"affectation_id": affectation.pk,
				"end_time": "2026-03-31T18:00",
			},
		)

		self.assertEqual(response.status_code, 200)
		affectation.refresh_from_db()
		self.assertIsNotNone(affectation.end_time)
