"""
Management command pour initialiser les vendeurs de test
"""
from django.core.management.base import BaseCommand
from vendeurs.models import Vendeur
import hashlib


class Command(BaseCommand):
    help = 'Initialise les vendeurs de test'

    def handle(self, *args, **options):
        # Définir le mot de passe
        password = 'password123'
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        vendeurs_data = [
            {
                'firstname': 'Alice',
                'lastname': 'Martin',
                'email': 'alice@soluVente.com',
                'phone': '06 12 34 56 78',
                'username': 'alice',
                'password_hash': password_hash,
                'commission_percent': 3.5,
            },
            {
                'firstname': 'Bob',
                'lastname': 'Dupont',
                'email': 'bob@soluVente.com',
                'phone': '06 87 65 43 21',
                'username': 'bob',
                'password_hash': password_hash,
                'commission_percent': 3.0,
            },
            {
                'firstname': 'Carol',
                'lastname': 'Bernard',
                'email': 'carol@soluVente.com',
                'phone': '06 11 22 33 44',
                'username': 'carol',
                'password_hash': password_hash,
                'commission_percent': 2.5,
            },
        ]
        
        for data in vendeurs_data:
            vendeur, created = Vendeur.objects.get_or_create(
                username=data['username'],
                defaults=data
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✓ Vendeur "{data["firstname"]} {data["lastname"]}" créé'
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        f'⚠ Vendeur "{data["firstname"]} {data["lastname"]}" existe déjà'
                    )
                )
        
        self.stdout.write(
            self.style.SUCCESS('\n✓ Vendeurs de test initialisés avec succès!')
        )
        self.stdout.write('Identifiants: alice / bob / carol (mot de passe: password123)')
