from django.core.management.base import BaseCommand
from clients.models import Customer, LoyaltyCard


class Command(BaseCommand):
    help = "Crée des clients de test pour l'application POS"

    def handle(self, *args, **options):
        # Vérifier s'il y a déjà des clients
        existing_customers = Customer.objects.count()
        if existing_customers > 0:
            self.stdout.write(f"Clients existants: {existing_customers}")
            return

        # Données de test
        customers_data = [
            {
                "name": "Marie Dupont",
                "email": "marie.dupont@email.com",
                "phone": "06 12 34 56 78",
                "tier": "PLATINE",
                "points": 450,
                "notes": "Cliente très fidèle",
            },
            {
                "name": "Jean Martin",
                "email": "jean.martin@email.com",
                "phone": "06 23 45 67 89",
                "tier": "OR",
                "points": 320,
                "notes": "Achats réguliers",
            },
            {
                "name": "Sophie Bernard",
                "email": "sophie.bernard@email.com",
                "phone": "06 34 56 78 90",
                "tier": "ARGENT",
                "points": 180,
                "notes": "Intéressée par les promotions",
            },
            {
                "name": "Pierre Leclerc",
                "email": "pierre.leclerc@email.com",
                "phone": "06 45 67 89 01",
                "tier": "STANDARD",
                "points": 45,
                "notes": "",
            },
            {
                "name": "Francoise Gautier",
                "email": "francoise.gautier@email.com",
                "phone": "06 56 78 90 12",
                "tier": "OR",
                "points": 290,
                "notes": "Préfère les paiements en espèces",
            },
            {
                "name": "Luc Moreau",
                "email": "luc.moreau@email.com",
                "phone": "06 67 89 01 23",
                "tier": "STANDARD",
                "points": 78,
                "notes": "Nouveau client",
            },
            {
                "name": "Anne Petit",
                "email": "anne.petit@email.com",
                "phone": "06 78 90 12 34",
                "tier": "ARGENT",
                "points": 165,
                "notes": "Articles bio préférés",
            },
            {
                "name": "Claude Roux",
                "email": "claude.roux@email.com",
                "phone": "06 89 01 23 45",
                "tier": "PLATINE",
                "points": 520,
                "notes": "VIP - Accès spécial",
            },
            {
                "name": "Isabelle Gérard",
                "email": "isabelle.gerard@email.com",
                "phone": "06 90 12 34 56",
                "tier": "STANDARD",
                "points": 55,
                "notes": "Achats en particulier le weekend",
            },
            {
                "name": "Michel Dufour",
                "email": "michel.dufour@email.com",
                "phone": "07 01 23 45 67",
                "tier": "OR",
                "points": 310,
                "notes": "Fidèle depuis 5 ans",
            },
            {
                "name": "Nicole Lafleur",
                "email": "nicole.lafleur@email.com",
                "phone": "07 12 34 56 78",
                "tier": "ARGENT",
                "points": 205,
                "notes": "Intéréssée par les newsletters",
            },
            {
                "name": "Robert Chevalier",
                "email": "robert.chevalier@email.com",
                "phone": "07 23 45 67 89",
                "tier": "STANDARD",
                "points": 30,
                "notes": "",
            },
        ]

        # Créer les clients
        created_count = 0
        for customer_data in customers_data:
            customer = Customer.objects.create(**customer_data)
            created_count += 1
            self.stdout.write(f"✓ Client '{customer.name}' créé ({customer.tier})")

        self.stdout.write(
            self.style.SUCCESS(f"\n✓ {created_count} clients créés avec succès")
        )
