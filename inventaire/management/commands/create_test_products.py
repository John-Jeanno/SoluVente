from django.core.management.base import BaseCommand
from inventaire.models import Product, Category

class Command(BaseCommand):
    help = 'Créer des catégories et produits de test pour le POS'

    def handle(self, *args, **options):
        products = Product.objects.all()
        self.stdout.write(f"Produits existants: {products.count()}")

        if products.count() == 0:
            # Créer les catégories
            categories_data = [
                "Boissons",
                "Boulangerie",
                "Épicerie",
                "Produits Laitiers",
                "Confiserie",
                "Fruits & Légumes",
            ]
            
            categories = {}
            for cat_name in categories_data:
                cat, created = Category.objects.get_or_create(name=cat_name)
                categories[cat_name] = cat
                if created:
                    self.stdout.write(f"✓ Catégorie '{cat_name}' créée")
            
            # Créer les produits
            products_data = [
                # Boissons
                {'name': 'Café Arabica', 'barcode': '001', 'price': 2.50, 'category': 'Boissons'},
                {'name': 'Thé Vert', 'barcode': '002', 'price': 1.80, 'category': 'Boissons'},
                {'name': 'Eau Minérale', 'barcode': '003', 'price': 1.00, 'category': 'Boissons'},
                {'name': 'Jus d\'Orange', 'barcode': '004', 'price': 2.20, 'category': 'Boissons'},
                
                # Boulangerie
                {'name': 'Pain Complet', 'barcode': '010', 'price': 1.80, 'category': 'Boulangerie'},
                {'name': 'Croissant', 'barcode': '011', 'price': 1.50, 'category': 'Boulangerie'},
                {'name': 'Baguette', 'barcode': '012', 'price': 1.20, 'category': 'Boulangerie'},
                {'name': 'Pain aux Raisins', 'barcode': '013', 'price': 2.00, 'category': 'Boulangerie'},
                
                # Épicerie
                {'name': 'Chocolat Noir', 'barcode': '020', 'price': 3.50, 'category': 'Épicerie'},
                {'name': 'Biscuits Sablés', 'barcode': '021', 'price': 2.80, 'category': 'Épicerie'},
                {'name': 'Miel', 'barcode': '022', 'price': 8.50, 'category': 'Épicerie'},
                {'name': 'Confiture', 'barcode': '023', 'price': 3.20, 'category': 'Épicerie'},
                
                # Produits Laitiers
                {'name': 'Lait Entier', 'barcode': '030', 'price': 1.60, 'category': 'Produits Laitiers'},
                {'name': 'Yaourt Nature', 'barcode': '031', 'price': 1.20, 'category': 'Produits Laitiers'},
                {'name': 'Fromage Blanc', 'barcode': '032', 'price': 2.40, 'category': 'Produits Laitiers'},
                {'name': 'Camembert', 'barcode': '033', 'price': 3.80, 'category': 'Produits Laitiers'},
                
                # Confiserie
                {'name': 'Bonbons Assortis', 'barcode': '040', 'price': 4.50, 'category': 'Confiserie'},
                {'name': 'Sucettes', 'barcode': '041', 'price': 0.80, 'category': 'Confiserie'},
                {'name': 'Chewing-gum', 'barcode': '042', 'price': 0.50, 'category': 'Confiserie'},
                {'name': 'Pâte à Mâcher', 'barcode': '043', 'price': 1.20, 'category': 'Confiserie'},
                
                # Fruits & Légumes
                {'name': 'Pommes (kg)', 'barcode': '050', 'price': 3.00, 'category': 'Fruits & Légumes'},
                {'name': 'Bananes (kg)', 'barcode': '051', 'price': 2.50, 'category': 'Fruits & Légumes'},
                {'name': 'Tomates (kg)', 'barcode': '052', 'price': 4.00, 'category': 'Fruits & Légumes'},
                {'name': 'Salade (pièce)', 'barcode': '053', 'price': 1.80, 'category': 'Fruits & Légumes'},
            ]
            
            count = 0
            for data in products_data:
                cat_name = data.pop('category')
                Product.objects.create(
                    **data,
                    category=categories[cat_name]
                )
                count += 1
            
            self.stdout.write(self.style.SUCCESS(f'✓ {count} produits créés dans {len(categories)} catégories'))
        else:
            self.stdout.write(f"Produits déjà présents dans la base ({products.count()})")

