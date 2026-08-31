from django.core.management.base import BaseCommand, CommandError
from codes.models import BarcodeEAN13, BarcodeLabel
from inventaire.models import Product
import random


class Command(BaseCommand):
    help = 'Générer des codes-barres EAN-13 pour les produits'

    def add_arguments(self, parser):
        parser.add_argument(
            '--all',
            action='store_true',
            help='Générer pour tous les produits sans code-barres',
        )
        parser.add_argument(
            '--product-id',
            type=int,
            help='ID du produit pour lequel générer un code-barres',
        )
        parser.add_argument(
            '--count',
            type=int,
            default=10,
            help='Nombre de codes-barres à générer (par défaut: 10)',
        )

    def handle(self, *args, **options):
        if options['all']:
            # Générer pour tous les produits sans code-barres
            products = Product.objects.filter(ean13_codes__isnull=True).distinct()
            if not products.exists():
                self.stdout.write(self.style.WARNING('Aucun produit sans code-barres trouvé'))
                return
            
            count = 0
            for product in products:
                if not BarcodeEAN13.objects.filter(product=product).exists():
                    ean13 = self.generate_ean13()
                    BarcodeEAN13.objects.create(
                        product=product,
                        ean13_code=ean13
                    )
                    count += 1
            
            self.stdout.write(self.style.SUCCESS(f'{count} codes-barres générés avec succès'))

        elif options['product_id']:
            # Générer pour un produit spécifique
            try:
                product = Product.objects.get(id=options['product_id'])
            except Product.DoesNotExist:
                raise CommandError(f'Produit avec l\'ID {options["product_id"]} non trouvé')
            
            if BarcodeEAN13.objects.filter(product=product).exists():
                raise CommandError(f'Le produit {product.name} possède déjà un code-barres')
            
            ean13 = self.generate_ean13()
            barcode = BarcodeEAN13.objects.create(
                product=product,
                ean13_code=ean13
            )
            
            self.stdout.write(self.style.SUCCESS(f'Code-barres généré: {ean13}'))
            self.stdout.write(f'Produit: {product.name}')
        
        else:
            # Générer un nombre de codes-barres arbitraires
            count = options['count']
            generated = 0
            
            for i in range(count):
                ean13 = self.generate_ean13()
                
                # Vérifier l'unicité
                if not BarcodeEAN13.objects.filter(ean13_code=ean13).exists():
                    # Assigner à un produit aléatoire s'il y a des produits disponibles
                    products = Product.objects.all()
                    if products.exists():
                        product = random.choice(products)
                        BarcodeEAN13.objects.create(
                            product=product,
                            ean13_code=ean13
                        )
                        generated += 1
            
            self.stdout.write(self.style.SUCCESS(f'{generated}/{count} codes-barres générés avec succès'))

    def generate_ean13(self):
        """Générer un code EAN-13 valide"""
        # Générer 12 chiffres aléatoires
        code = ''.join([str(random.randint(0, 9)) for _ in range(12)])
        
        # Calculer la clé de contrôle (checksum)
        total = 0
        for i, digit in enumerate(code):
            if i % 2 == 0:
                total += int(digit) * 1
            else:
                total += int(digit) * 3
        
        check_digit = (10 - (total % 10)) % 10
        ean13 = code + str(check_digit)
        
        # Vérifier l'unicité
        while BarcodeEAN13.objects.filter(ean13_code=ean13).exists():
            code = ''.join([str(random.randint(0, 9)) for _ in range(12)])
            total = 0
            for i, digit in enumerate(code):
                if i % 2 == 0:
                    total += int(digit) * 1
                else:
                    total += int(digit) * 3
            check_digit = (10 - (total % 10)) % 10
            ean13 = code + str(check_digit)
        
        return ean13
