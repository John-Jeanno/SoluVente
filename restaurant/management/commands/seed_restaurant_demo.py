from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction

from PIL import Image, ImageDraw, ImageFont

from restaurant.models import RestaurantCategory, RestaurantProduct, RestaurantSale


class Command(BaseCommand):
    help = 'Crée des données de démonstration pour le module restaurant avec images produit.'

    @transaction.atomic
    def handle(self, *args, **options):
        payload = {
            'Petit déjeuner': [
                ('Café Touba', 'Café épicé servi chaud.', '800.00', '#7c4a21'),
                ('Croissant beurre', 'Viennoiserie croustillante du matin.', '1200.00', '#c0841a'),
            ],
            'Plats': [
                ('Thiéboudienne', 'Plat du jour à base de poisson et riz.', '4500.00', '#b45309'),
                ('Burger grillé', 'Burger maison servi minute.', '3500.00', '#dc6b2f'),
            ],
            'Boissons': [
                ('Jus de bissap', 'Boisson fraîche locale.', '1000.00', '#7f1d5a'),
                ('Eau minérale', 'Bouteille d’eau fraîche.', '600.00', '#0f766e'),
            ],
            'Desserts': [
                ('Salade de fruits', 'Dessert frais de saison.', '1800.00', '#15803d'),
                ('Tarte citron', 'Part de tarte citron maison.', '2500.00', '#ca8a04'),
            ],
        }

        categories_count = 0
        products_count = 0

        for category_name, products in payload.items():
            category, created = RestaurantCategory.objects.get_or_create(
                name=category_name,
                defaults={
                    'description': f'Catégorie de démonstration {category_name}',
                    'actif': True,
                    'ordre': categories_count,
                },
            )
            if created:
                categories_count += 1

            for index, (name, description, price, color) in enumerate(products, start=1):
                product, product_created = RestaurantProduct.objects.get_or_create(
                    name=name,
                    defaults={
                        'category': category,
                        'description': description,
                        'price': price,
                        'ordre': index,
                        'actif': True,
                    },
                )

                updated = False
                if product.category_id != category.id:
                    product.category = category
                    updated = True
                if not product.description:
                    product.description = description
                    updated = True
                if not product.price:
                    product.price = price
                    updated = True
                if not product.image:
                    image_file = self._build_image(name, color)
                    product.image.save(f'{self._slugify(name)}.png', image_file, save=False)
                    updated = True
                if product_created or updated:
                    product.save()

                products_count += 1

        self.stdout.write(self.style.SUCCESS('Données restaurant de démonstration disponibles.'))
        self.stdout.write(
            f"Catégories actives: {RestaurantCategory.objects.filter(actif=True).count()} | "
            f"Produits actifs: {RestaurantProduct.objects.filter(actif=True).count()} | "
            f"Ventes restaurant existantes: {RestaurantSale.objects.count()}"
        )

    def _build_image(self, title, background):
        image = Image.new('RGB', (640, 640), background)
        draw = ImageDraw.Draw(image)
        font = ImageFont.load_default()

        draw.rounded_rectangle((40, 40, 600, 600), radius=36, outline='white', width=4)
        draw.text((60, 120), 'RESTAURANT', fill='white', font=font)
        draw.text((60, 170), title[:24], fill='white', font=font)
        draw.text((60, 220), 'SoluVente', fill='white', font=font)

        buffer = BytesIO()
        image.save(buffer, format='PNG')
        return ContentFile(buffer.getvalue())

    def _slugify(self, value):
        return ''.join(char.lower() if char.isalnum() else '-' for char in value).strip('-')
