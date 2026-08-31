from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import (
    CategorieVehicule,
    Laveur,
    LavageVehicule,
    ProprietaireVehicule,
    TarifLavage,
    Vehicule,
)


class LaverieModelsTests(TestCase):
    def test_vehicle_plate_is_normalized_and_lavage_price_defaults_to_tarif(self):
        proprietaire = ProprietaireVehicule.objects.create(
            nom_complet='Amadou Ndiaye',
            telephone='770000000',
        )
        categorie = CategorieVehicule.objects.create(nom='SUV')
        vehicule = Vehicule.objects.create(
            proprietaire=proprietaire,
            categorie=categorie,
            immatriculation=' dk 1234 ab ',
            marque='Toyota',
            modele='RAV4',
        )
        tarif = TarifLavage.objects.create(
            categorie=categorie,
            type_service='COMPLET',
            prix=Decimal('15000.00'),
        )
        laveur = Laveur.objects.create(nom_complet='Moussa Fall', telephone='770123456')

        lavage = LavageVehicule.objects.create(
            vehicule=vehicule,
            tarif=tarif,
            laveur=laveur,
        )

        self.assertEqual(vehicule.immatriculation, 'DK 1234 AB')
        self.assertEqual(lavage.prix_applique, Decimal('15000.00'))
        self.assertEqual(lavage.laveur, laveur)


class LaverieDashboardTests(TestCase):
    def test_dashboard_requires_login_and_renders_when_authenticated(self):
        response = self.client.get(reverse('laverie:dashboard'))
        self.assertEqual(response.status_code, 302)

        user = get_user_model().objects.create_superuser(
            username='adminlaverie',
            email='admin@example.com',
            password='testpass123',
        )
        self.client.force_login(user)
        response = self.client.get(reverse('laverie:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Laverie auto')

    def test_dashboard_can_assign_laveur_when_creating_lavage(self):
        user = get_user_model().objects.create_superuser(
            username='adminlaverie2',
            email='admin2@example.com',
            password='testpass123',
        )
        self.client.force_login(user)

        proprietaire = ProprietaireVehicule.objects.create(
            nom_complet='Fatou Ba',
            telephone='771111111',
        )
        categorie = CategorieVehicule.objects.create(nom='Berline')
        vehicule = Vehicule.objects.create(
            proprietaire=proprietaire,
            categorie=categorie,
            immatriculation='AA 4567 BB',
            marque='Hyundai',
            modele='Elantra',
        )
        tarif = TarifLavage.objects.create(
            categorie=categorie,
            type_service='PREMIUM',
            prix=Decimal('12000.00'),
        )
        laveur = Laveur.objects.create(nom_complet='Ibrahima Sow', telephone='772222222')

        response = self.client.post(
            reverse('laverie:dashboard'),
            {
                'action': 'create_lavage',
                'vehicule_id': str(vehicule.id),
                'tarif_id': str(tarif.id),
                'laveur_id': str(laveur.id),
                'mode_paiement': 'ESP',
                'statut': 'EN_COURS',
                'observations': 'Nettoyage rapide',
            },
        )

        self.assertEqual(response.status_code, 200)
        lavage = LavageVehicule.objects.get()
        self.assertEqual(lavage.laveur, laveur)
        self.assertContains(response, 'Ibrahima Sow')

    def test_rapport_laveurs_displays_selected_worker_summary(self):
        user = get_user_model().objects.create_superuser(
            username='adminlaverie3',
            email='admin3@example.com',
            password='testpass123',
        )
        self.client.force_login(user)

        proprietaire = ProprietaireVehicule.objects.create(
            nom_complet='Sokhna Diop',
            telephone='773333333',
        )
        categorie = CategorieVehicule.objects.create(nom='4x4')
        vehicule = Vehicule.objects.create(
            proprietaire=proprietaire,
            categorie=categorie,
            immatriculation='LG 9999 ZZ',
            marque='Nissan',
            modele='Patrol',
        )
        tarif = TarifLavage.objects.create(
            categorie=categorie,
            type_service='COMPLET',
            prix=Decimal('18000.00'),
        )
        laveur_1 = Laveur.objects.create(nom_complet='Cheikh Sy')
        Laveur.objects.create(nom_complet='Alioune Gueye')

        LavageVehicule.objects.create(
            vehicule=vehicule,
            tarif=tarif,
            laveur=laveur_1,
            statut='TERMINE',
        )

        response = self.client.get(reverse('laverie:rapport_laveurs'), {'laveur': laveur_1.id})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rapport des laveurs')
        self.assertContains(response, 'Cheikh Sy')
        self.assertEqual(response.context['selected_laveur'], laveur_1.id)
        self.assertEqual(len(response.context['synthese_laveurs']), 1)
        self.assertEqual(response.context['synthese_laveurs'][0]['laveur'], laveur_1)