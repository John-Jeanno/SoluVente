from datetime import timedelta
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from achats.models import Supplier
from inventaire.models import Category, Entrepot, MouvementStock, Product, Stock
from laverie.models import CategorieVehicule, ProprietaireVehicule, Vehicule

from .models import AffectationEntretien, BonSortieAtelier, EntretienVehicule, PieceConsommee, Technicien, TypeEntretien


class EntretienSeedCommandTests(TestCase):
    def test_seed_entretien_demo_is_idempotent_and_populates_module(self):
        call_command('seed_entretien_demo', stdout=StringIO())
        call_command('seed_entretien_demo', stdout=StringIO())

        self.assertEqual(Technicien.objects.filter(nom_complet__in=['Cheikh Atelier', 'Awa Freinage', 'Moussa Electricite']).count(), 3)
        self.assertEqual(EntretienVehicule.objects.filter(reference__startswith='ENT-DEMO-').count(), 3)
        self.assertEqual(BonSortieAtelier.objects.filter(reference='BSA-DEMO-001').count(), 1)
        self.assertGreaterEqual(PieceConsommee.objects.filter(commentaire__icontains='Seed demo').count(), 3)
        self.assertEqual(BonSortieAtelier.objects.get(reference='BSA-DEMO-001').statut, 'VALIDE')


class EntretienModelsTests(TestCase):
    def _create_vehicle(self):
        proprietaire = ProprietaireVehicule.objects.create(
            nom_complet='Mamadou Sarr',
            telephone='770000001',
        )
        categorie = CategorieVehicule.objects.create(nom='Pickup')
        return Vehicule.objects.create(
            proprietaire=proprietaire,
            categorie=categorie,
            immatriculation='DK 4000 ZX',
            marque='Ford',
            modele='Ranger',
        )

    def test_entretien_defaults_main_doeuvre_cost_from_type_and_computes_total(self):
        vehicule = self._create_vehicle()
        type_entretien = TypeEntretien.objects.create(
            nom='Révision générale',
            categorie='PREVENTIF',
            cout_base=Decimal('35000.00'),
        )

        entretien = EntretienVehicule.objects.create(
            vehicule=vehicule,
            type_entretien=type_entretien,
            cout_pieces=Decimal('15000.00'),
        )

        self.assertEqual(entretien.cout_main_oeuvre, Decimal('35000.00'))
        self.assertEqual(entretien.total_cout, Decimal('50000.00'))

    def test_piece_consommee_augments_total_entretien(self):
        vehicule = self._create_vehicle()
        type_entretien = TypeEntretien.objects.create(nom='Réparation train avant', categorie='CORRECTIF')
        supplier = Supplier.objects.create(name='Atelier Pièces Dakar')
        category = Category.objects.create(name='Pièces auto')
        product = Product.objects.create(name='Plaquette de frein', category=category, price=Decimal('4500.00'), purchase_price=Decimal('3200.00'))

        entretien = EntretienVehicule.objects.create(
            vehicule=vehicule,
            type_entretien=type_entretien,
            cout_main_oeuvre=Decimal('20000.00'),
            cout_pieces=Decimal('1000.00'),
        )
        PieceConsommee.objects.create(
            entretien=entretien,
            produit=product,
            fournisseur=supplier,
            quantite=2,
        )

        entretien.refresh_from_db()
        self.assertEqual(entretien.total_cout_pieces, Decimal('7400.00'))
        self.assertEqual(entretien.total_cout, Decimal('27400.00'))

    def test_affectation_rejects_end_time_before_start_time(self):
        vehicule = self._create_vehicle()
        type_entretien = TypeEntretien.objects.create(nom='Diagnostic moteur', categorie='DIAGNOSTIC')
        technicien = Technicien.objects.create(nom_complet='Seydou Faye')
        entretien = EntretienVehicule.objects.create(vehicule=vehicule, type_entretien=type_entretien)

        affectation = AffectationEntretien(
            entretien=entretien,
            technicien=technicien,
            start_time=timezone.now(),
            end_time=timezone.now() - timedelta(hours=1),
        )

        with self.assertRaises(ValidationError):
            affectation.full_clean()

    def test_bon_sortie_validation_decrements_stock_and_creates_movement(self):
        vehicule = self._create_vehicle()
        type_entretien = TypeEntretien.objects.create(nom='Remplacement filtre', categorie='PREVENTIF')
        supplier = Supplier.objects.create(name='Fournisseur Atelier Test')
        entrepot = Entrepot.objects.create(name='Magasin principal')
        category = Category.objects.create(name='Filtres')
        product = Product.objects.create(name='Filtre à huile', category=category, price=Decimal('5000.00'), purchase_price=Decimal('3500.00'))
        Stock.objects.create(product=product, entrepot=entrepot, quantite=8)
        entretien = EntretienVehicule.objects.create(vehicule=vehicule, type_entretien=type_entretien)

        bon_sortie = BonSortieAtelier.objects.create(
            entretien=entretien,
            fournisseur=supplier,
            entrepot_source=entrepot,
        )
        PieceConsommee.objects.create(
            entretien=entretien,
            bon_sortie=bon_sortie,
            produit=product,
            fournisseur=supplier,
            quantite=3,
        )

        bon_sortie.valider()

        bon_sortie.refresh_from_db()
        stock = Stock.objects.get(product=product, entrepot=entrepot)
        self.assertEqual(bon_sortie.statut, 'VALIDE')
        self.assertEqual(stock.quantite, 5)
        self.assertTrue(MouvementStock.objects.filter(product=product, type='SORTIE_ATELIER').exists())


class EntretienDashboardTests(TestCase):
    def _create_vehicle(self):
        proprietaire = ProprietaireVehicule.objects.create(
            nom_complet='Awa Ndiaye',
            telephone='771234567',
        )
        categorie = CategorieVehicule.objects.create(nom='SUV entretien')
        return Vehicule.objects.create(
            proprietaire=proprietaire,
            categorie=categorie,
            immatriculation='LG 2026 AB',
            marque='Toyota',
            modele='Prado',
        )

    def test_dashboard_requires_login_and_renders_when_authenticated(self):
        response = self.client.get(reverse('entretien:dashboard'))
        self.assertEqual(response.status_code, 302)

        user = get_user_model().objects.create_superuser(
            username='adminentretien',
            email='entretien@example.com',
            password='testpass123',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('entretien:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Entretien véhicule')

    def test_dashboard_can_create_entretien_and_assign_technicien(self):
        user = get_user_model().objects.create_superuser(
            username='adminentretien2',
            email='entretien2@example.com',
            password='testpass123',
        )
        self.client.force_login(user)

        vehicule = self._create_vehicle()
        type_entretien = TypeEntretien.objects.create(
            nom='Vidange complète',
            categorie='VIDANGE',
            cout_base=Decimal('12000.00'),
        )
        technicien = Technicien.objects.create(nom_complet='Ameth Diallo', specialite='Mécanique')

        response = self.client.post(
            reverse('entretien:dashboard'),
            {
                'action': 'create_entretien',
                'vehicule_id': str(vehicule.id),
                'type_entretien_id': str(type_entretien.id),
                'technicien_id': str(technicien.id),
                'role': 'PRINCIPAL',
                'priorite': 'HAUTE',
                'statut': 'EN_COURS',
                'kilometrage': '85000',
                'cout_pieces': '5000',
                'description_panne': 'Révision périodique',
            },
        )

        self.assertEqual(response.status_code, 200)
        entretien = EntretienVehicule.objects.get()
        self.assertEqual(entretien.statut, 'EN_COURS')
        self.assertEqual(entretien.kilometrage, 85000)
        self.assertEqual(entretien.affectations.get().technicien, technicien)
        self.assertContains(response, 'Ameth Diallo')

    def test_dashboard_can_create_and_validate_bon_sortie(self):
        user = get_user_model().objects.create_superuser(
            username='adminentretien4',
            email='entretien4@example.com',
            password='testpass123',
        )
        self.client.force_login(user)

        vehicule = self._create_vehicle()
        type_entretien = TypeEntretien.objects.create(nom='Vidange filtre', categorie='VIDANGE')
        entretien = EntretienVehicule.objects.create(vehicule=vehicule, type_entretien=type_entretien)
        supplier = Supplier.objects.create(name='Pièces Express')
        entrepot = Entrepot.objects.create(name='Atelier central')
        category = Category.objects.create(name='Consommables moteur')
        product = Product.objects.create(name='Filtre gasoil', category=category, price=Decimal('9000.00'), purchase_price=Decimal('7000.00'))
        Stock.objects.create(product=product, entrepot=entrepot, quantite=4)

        response = self.client.post(
            reverse('entretien:dashboard'),
            {
                'action': 'create_bon_sortie',
                'sortie_entretien_id': str(entretien.id),
                'sortie_produit_id': str(product.id),
                'entrepot_source_id': str(entrepot.id),
                'sortie_fournisseur_id': str(supplier.id),
                'sortie_quantite': '2',
                'sortie_prix_unitaire': '7000',
            },
        )

        self.assertEqual(response.status_code, 200)
        bon_sortie = BonSortieAtelier.objects.get()
        self.assertEqual(bon_sortie.statut, 'VALIDE')
        self.assertContains(response, bon_sortie.reference)
        self.assertEqual(Stock.objects.get(product=product, entrepot=entrepot).quantite, 2)

    def test_rapport_techniciens_displays_selected_summary(self):
        user = get_user_model().objects.create_superuser(
            username='adminentretien3',
            email='entretien3@example.com',
            password='testpass123',
        )
        self.client.force_login(user)

        vehicule = self._create_vehicle()
        type_entretien = TypeEntretien.objects.create(nom='Freinage avant', categorie='FREINAGE')
        technicien_1 = Technicien.objects.create(nom_complet='Cheikh Touré')
        Technicien.objects.create(nom_complet='Aliou Kane')
        entretien = EntretienVehicule.objects.create(
            vehicule=vehicule,
            type_entretien=type_entretien,
            statut='TERMINE',
            cout_main_oeuvre=Decimal('18000.00'),
        )
        AffectationEntretien.objects.create(entretien=entretien, technicien=technicien_1)

        response = self.client.get(reverse('entretien:rapport_techniciens'), {'technicien': technicien_1.id})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rapport techniciens')
        self.assertContains(response, 'Cheikh Touré')
        self.assertEqual(response.context['selected_technicien'], technicien_1.id)
        self.assertEqual(len(response.context['synthese_techniciens']), 1)
        self.assertEqual(response.context['synthese_techniciens'][0]['technicien'], technicien_1)
