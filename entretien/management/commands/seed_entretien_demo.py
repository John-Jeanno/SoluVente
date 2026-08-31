from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from achats.models import Supplier
from inventaire.models import Category, Entrepot, Product, Rayon, Stock
from laverie.models import CategorieVehicule, ProprietaireVehicule, Vehicule

from entretien.models import (
    AffectationEntretien,
    BonSortieAtelier,
    EntretienVehicule,
    PieceConsommee,
    PrioriteEntretien,
    RoleTechnicien,
    StatutBonSortieAtelier,
    StatutEntretien,
    Technicien,
    TypeEntretien,
)


class Command(BaseCommand):
    help = 'Cree un jeu de donnees de demonstration pour le module entretien atelier.'

    @transaction.atomic
    def handle(self, *args, **options):
        now = timezone.now()

        entrepot, _ = Entrepot.objects.get_or_create(
            name='Atelier Central Demo',
            defaults={'adresse': 'Zone industrielle - Dakar'},
        )
        rayon, _ = Rayon.objects.get_or_create(name='Rayon Atelier Demo', entrepot=entrepot)
        categorie_pieces, _ = Category.objects.get_or_create(name='Pièces Atelier Demo')

        suppliers = self._seed_suppliers()
        products = self._seed_products(categorie_pieces)
        self._seed_stock(entrepot, rayon, products)

        proprietaires = self._seed_proprietaires()
        categories = self._seed_vehicle_categories()
        vehicules = self._seed_vehicules(proprietaires, categories)
        techniciens = self._seed_techniciens()
        types = self._seed_types_entretien()

        entretiens = self._seed_entretiens(now, vehicules, types)
        self._seed_affectations(now, entretiens, techniciens)
        self._seed_pieces_hors_bon(entretiens, products, suppliers)
        self._seed_bon_sortie(now, entrepot, entretiens['ENT-DEMO-002'], suppliers[0], products)

        self.stdout.write(self.style.SUCCESS('Donnees de demonstration entretien disponibles.'))
        self.stdout.write(
            f"Entretiens demo: {EntretienVehicule.objects.filter(reference__startswith='ENT-DEMO-').count()} | "
            f"Bons de sortie demo: {BonSortieAtelier.objects.filter(reference__startswith='BSA-DEMO-').count()} | "
            f"Pieces demo: {PieceConsommee.objects.filter(commentaire__icontains='Seed demo').count()}"
        )

    def _seed_suppliers(self):
        data = [
            ('Atelier Pieces Dakar', 'atelier.dakar@soluvente.local', '+221770100100'),
            ('Meca Supply Senegal', 'meca.supply@soluvente.local', '+221770100101'),
        ]
        rows = []
        for name, email, phone in data:
            obj, _ = Supplier.objects.get_or_create(
                name=name,
                defaults={
                    'email': email,
                    'phone': phone,
                    'address': 'Dakar',
                    'payment_terms': '15 jours',
                },
            )
            rows.append(obj)
        return rows

    def _seed_products(self, categorie_pieces):
        data = [
            ('ENT-PROD-001', 'Filtre a huile demo', '4500.00', '3200.00'),
            ('ENT-PROD-002', 'Plaquettes de frein demo', '18000.00', '14500.00'),
            ('ENT-PROD-003', 'Ampoule phare demo', '3500.00', '2400.00'),
        ]
        rows = []
        for barcode, name, price, purchase_price in data:
            obj, _ = Product.objects.get_or_create(
                barcode=barcode,
                defaults={
                    'name': name,
                    'category': categorie_pieces,
                    'price': Decimal(price),
                    'purchase_price': Decimal(purchase_price),
                    'sale_price': Decimal(price),
                    'stock_minimum': 3,
                },
            )
            rows.append(obj)
        return rows

    def _seed_stock(self, entrepot, rayon, products):
        quantities = [12, 10, 15]
        for product, quantity in zip(products, quantities):
            Stock.objects.get_or_create(
                product=product,
                entrepot=entrepot,
                rayon=rayon,
                defaults={'quantite': quantity},
            )

    def _seed_proprietaires(self):
        data = [
            ('Mamadou Atelier', '+221775001001', 'mamadou.atelier@soluvente.local'),
            ('Khady Garage', '+221775001002', 'khady.garage@soluvente.local'),
            ('Ibra Maintenance', '+221775001003', 'ibra.maintenance@soluvente.local'),
        ]
        rows = []
        for nom, telephone, email in data:
            obj, _ = ProprietaireVehicule.objects.get_or_create(
                telephone=telephone,
                defaults={'nom_complet': nom, 'email': email, 'adresse': 'Dakar'},
            )
            rows.append(obj)
        return rows

    def _seed_vehicle_categories(self):
        names = ['Berline Entretien Demo', 'SUV Entretien Demo', 'Utilitaire Entretien Demo']
        rows = []
        for name in names:
            obj, _ = CategorieVehicule.objects.get_or_create(
                nom=name,
                defaults={'description': f'Categorie demo {name}'},
            )
            rows.append(obj)
        return rows

    def _seed_vehicules(self, proprietaires, categories):
        data = [
            ('DK-ET-001', 'Toyota', 'Hilux', proprietaires[0], categories[2], 'Gris', 2021),
            ('DK-ET-002', 'Hyundai', 'Tucson', proprietaires[1], categories[1], 'Noir', 2022),
            ('DK-ET-003', 'Peugeot', '301', proprietaires[2], categories[0], 'Blanc', 2020),
        ]
        rows = []
        for immatriculation, marque, modele, proprietaire, categorie, couleur, annee in data:
            obj, _ = Vehicule.objects.get_or_create(
                immatriculation=immatriculation,
                defaults={
                    'proprietaire': proprietaire,
                    'categorie': categorie,
                    'marque': marque,
                    'modele': modele,
                    'couleur': couleur,
                    'annee': annee,
                },
            )
            rows.append(obj)
        return rows

    def _seed_techniciens(self):
        data = [
            ('Cheikh Atelier', 'Mecanique generale', '+221776001001'),
            ('Awa Freinage', 'Freinage et train roulant', '+221776001002'),
            ('Moussa Electricite', 'Electricite auto', '+221776001003'),
        ]
        rows = []
        for nom, specialite, telephone in data:
            obj, _ = Technicien.objects.get_or_create(
                nom_complet=nom,
                defaults={'specialite': specialite, 'telephone': telephone, 'actif': True},
            )
            rows.append(obj)
        return rows

    def _seed_types_entretien(self):
        data = [
            ('Vidange premium demo', 'VIDANGE', '15000.00', '1.50'),
            ('Freinage complet demo', 'FREINAGE', '28000.00', '2.50'),
            ('Diagnostic electrique demo', 'DIAGNOSTIC', '12000.00', '1.00'),
        ]
        rows = []
        for nom, categorie, cout_base, duree in data:
            obj, _ = TypeEntretien.objects.get_or_create(
                nom=nom,
                defaults={
                    'categorie': categorie,
                    'cout_base': Decimal(cout_base),
                    'duree_estimee_heures': Decimal(duree),
                    'actif': True,
                    'description': f'Type demo {nom}',
                },
            )
            rows.append(obj)
        return rows

    def _seed_entretiens(self, now, vehicules, types):
        data = [
            {
                'reference': 'ENT-DEMO-001',
                'vehicule': vehicules[0],
                'type_entretien': types[0],
                'date_reception': now - timedelta(days=1, hours=4),
                'date_prevue': timezone.localdate() + timedelta(days=1),
                'date_debut': now - timedelta(days=1, hours=2),
                'statut': StatutEntretien.EN_COURS,
                'priorite': PrioriteEntretien.HAUTE,
                'kilometrage': 84500,
                'description_panne': 'Vidange periodique et controle general.',
                'travaux_effectues': 'Vidange en cours, filtres controles.',
                'cout_main_oeuvre': Decimal('15000.00'),
                'cout_pieces': Decimal('0.00'),
                'observations': 'Vehicle prioritaire flotte logistique.',
            },
            {
                'reference': 'ENT-DEMO-002',
                'vehicule': vehicules[1],
                'type_entretien': types[1],
                'date_reception': now - timedelta(days=3),
                'date_prevue': timezone.localdate() - timedelta(days=1),
                'date_debut': now - timedelta(days=2, hours=6),
                'date_fin': now - timedelta(days=1, hours=2),
                'statut': StatutEntretien.TERMINE,
                'priorite': PrioriteEntretien.URGENTE,
                'kilometrage': 62340,
                'description_panne': 'Bruit de freinage et distance d\'arret allongee.',
                'travaux_effectues': 'Remplacement plaquettes et purge du circuit.',
                'cout_main_oeuvre': Decimal('28000.00'),
                'cout_pieces': Decimal('0.00'),
                'observations': 'Test route concluant.',
            },
            {
                'reference': 'ENT-DEMO-003',
                'vehicule': vehicules[2],
                'type_entretien': types[2],
                'date_reception': now - timedelta(hours=8),
                'date_prevue': timezone.localdate() + timedelta(days=2),
                'statut': StatutEntretien.PLANIFIE,
                'priorite': PrioriteEntretien.NORMALE,
                'kilometrage': 41220,
                'description_panne': 'Temoin batterie intermittent.',
                'travaux_effectues': '',
                'cout_main_oeuvre': Decimal('12000.00'),
                'cout_pieces': Decimal('0.00'),
                'observations': 'Attente disponibilite electricien.',
            },
        ]
        rows = {}
        for payload in data:
            reference = payload['reference']
            defaults = payload.copy()
            defaults.pop('reference')
            obj, created = EntretienVehicule.objects.get_or_create(reference=reference, defaults=defaults)
            if not created:
                for field, value in defaults.items():
                    setattr(obj, field, value)
                obj.save()
            rows[reference] = obj
        return rows

    def _seed_affectations(self, now, entretiens, techniciens):
        affectations = [
            {
                'entretien': entretiens['ENT-DEMO-001'],
                'technicien': techniciens[0],
                'role': RoleTechnicien.PRINCIPAL,
                'start_time': now - timedelta(days=1, hours=2),
                'end_time': None,
                'notes': 'Seed demo principal actif',
            },
            {
                'entretien': entretiens['ENT-DEMO-002'],
                'technicien': techniciens[1],
                'role': RoleTechnicien.PRINCIPAL,
                'start_time': now - timedelta(days=2, hours=5),
                'end_time': now - timedelta(days=1, hours=2),
                'notes': 'Seed demo principal termine',
            },
            {
                'entretien': entretiens['ENT-DEMO-003'],
                'technicien': techniciens[2],
                'role': RoleTechnicien.PRINCIPAL,
                'start_time': now - timedelta(hours=6),
                'end_time': None,
                'notes': 'Seed demo diagnostic planifie',
            },
        ]
        for payload in affectations:
            affectation = AffectationEntretien.objects.filter(notes=payload['notes']).first()
            if affectation is None:
                AffectationEntretien.objects.create(**payload)
                continue

            affectation.entretien = payload['entretien']
            affectation.technicien = payload['technicien']
            affectation.role = payload['role']
            affectation.start_time = payload['start_time']
            affectation.end_time = payload['end_time']
            affectation.save()

    def _seed_pieces_hors_bon(self, entretiens, products, suppliers):
        PieceConsommee.objects.get_or_create(
            entretien=entretiens['ENT-DEMO-001'],
            produit=products[0],
            commentaire='Seed demo piece hors bon',
            defaults={
                'fournisseur': suppliers[1],
                'quantite': 1,
                'prix_unitaire': products[0].purchase_price or products[0].price,
            },
        )

    def _seed_bon_sortie(self, now, entrepot, entretien, fournisseur, products):
        bon_sortie, _ = BonSortieAtelier.objects.get_or_create(
            reference='BSA-DEMO-001',
            defaults={
                'entretien': entretien,
                'fournisseur': fournisseur,
                'entrepot_source': entrepot,
                'date_sortie': now - timedelta(days=1, hours=3),
                'notes': 'Seed demo bon de sortie atelier',
            },
        )

        if bon_sortie.entretien_id != entretien.id:
            bon_sortie.entretien = entretien
            bon_sortie.fournisseur = fournisseur
            bon_sortie.entrepot_source = entrepot
            bon_sortie.notes = 'Seed demo bon de sortie atelier'
            bon_sortie.save()

        PieceConsommee.objects.get_or_create(
            entretien=entretien,
            bon_sortie=bon_sortie,
            produit=products[1],
            commentaire='Seed demo bon sortie plaquettes',
            defaults={
                'fournisseur': fournisseur,
                'quantite': 1,
                'prix_unitaire': products[1].purchase_price or products[1].price,
            },
        )
        PieceConsommee.objects.get_or_create(
            entretien=entretien,
            bon_sortie=bon_sortie,
            produit=products[2],
            commentaire='Seed demo bon sortie ampoule',
            defaults={
                'fournisseur': fournisseur,
                'quantite': 2,
                'prix_unitaire': products[2].purchase_price or products[2].price,
            },
        )

        if bon_sortie.statut != StatutBonSortieAtelier.VALIDE:
            bon_sortie.valider()
