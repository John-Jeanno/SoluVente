from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from vendeurs.models import CaisseSession, Vendeur, VentesVendeur
from ventes.models import Sale

from .models import (
    RestaurantCategory,
    RestaurantPayment,
    RestaurantProduct,
    RestaurantSale,
    RestaurantSaleItem,
    RestaurantTable,
)


GIF_BYTES = (
    b'GIF87a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!'
    b'\xf9\x04\x01\n\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02L\x01\x00;'
)


class RestaurantPosTests(TestCase):
    def setUp(self):
        self.category = RestaurantCategory.objects.create(name='Plats', ordre=1)
        self.table = RestaurantTable.objects.create(name='Table 1', seats=4)
        self.product = RestaurantProduct.objects.create(
            category=self.category,
            name='Burger maison',
            price=Decimal('3500.00'),
            image=SimpleUploadedFile('burger.gif', GIF_BYTES, content_type='image/gif'),
        )
        self.vendeur = Vendeur.objects.create(
            firstname='Aminata',
            lastname='Ba',
            email='aminata.restaurant@example.com',
            username='aminata-restaurant',
            password_hash='temp',
        )
        self.vendeur.set_password('restaurant123')
        self.vendeur.save(update_fields=['password_hash'])
        self.caisse = CaisseSession.objects.create(
            vendeur=self.vendeur,
            montant_ouverture=Decimal('10000.00'),
            statut='ouverte',
        )

        session = self.client.session
        session['vendeur_id'] = self.vendeur.id
        session['vendeur_name'] = self.vendeur.full_name
        session.save()

    def test_restaurant_pos_lists_products_and_switches(self):
        response = self.client.get(reverse('restaurant:pos'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Burger maison')
        self.assertIn(self.table, response.context['restaurant_tables'])
        self.assertContains(response, reverse('ventes:pos'))
        self.assertContains(response, self.product.image.url)

    def test_restaurant_checkout_creates_restaurant_sale_without_touching_boutique_sales(self):
        self.client.post(reverse('restaurant:pos'), {'action': 'add', 'product_id': self.product.id, 'quantity': '2'})
        response = self.client.post(
            reverse('restaurant:pos'),
            {'action': 'checkout', 'payment_method': 'ESP', 'payment_amount': '7000', 'restaurant_table': str(self.table.id)},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(RestaurantSale.objects.count(), 1)
        self.assertEqual(RestaurantSaleItem.objects.count(), 1)
        self.assertEqual(RestaurantPayment.objects.count(), 1)
        self.assertEqual(VentesVendeur.objects.count(), 1)
        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(RestaurantSale.objects.get().table, self.table)
        self.assertContains(response, 'Vente restaurant enregistrée avec succès')

    def test_boutique_pos_exposes_restaurant_switch(self):
        response = self.client.get(reverse('ventes:pos'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse('restaurant:pos'))
        self.assertContains(response, 'Restaurant')

    def test_restaurant_sale_item_recalculates_sale_total(self):
        sale = RestaurantSale.objects.create(vendeur=self.vendeur, caisse_session=self.caisse)

        RestaurantSaleItem.objects.create(
            sale=sale,
            product=self.product,
            quantity=3,
            price=Decimal('3500.00'),
        )

        sale.refresh_from_db()
        self.assertEqual(sale.total, Decimal('10500.00'))


class RestaurantSeedCommandTests(TestCase):
    def test_seed_restaurant_demo_is_idempotent_and_creates_images(self):
        call_command('seed_restaurant_demo', stdout=StringIO())
        call_command('seed_restaurant_demo', stdout=StringIO())

        self.assertGreaterEqual(RestaurantCategory.objects.filter(actif=True).count(), 4)
        self.assertGreaterEqual(RestaurantProduct.objects.filter(actif=True).count(), 8)
        self.assertTrue(RestaurantProduct.objects.filter(image__isnull=False).exclude(image='').exists())


class RestaurantAdminTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='adminrestaurant',
            email='adminrestaurant@example.com',
            password='adminpass123',
        )
        self.client.force_login(self.user)
        self.category = RestaurantCategory.objects.create(name='Desserts')
        RestaurantProduct.objects.create(category=self.category, name='Tarte citron', price=Decimal('2500.00'))

    def test_restaurant_admin_pages_are_available(self):
        response = self.client.get(reverse('admin:restaurant_restaurantproduct_changelist'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Tarte citron')

    def test_admin_index_displays_restaurant_module(self):
        response = self.client.get(reverse('admin:index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Restaurant')

    def test_admin_restaurantsale_add_page_loads(self):
        response = self.client.get(reverse('admin:restaurant_restaurantsale_add'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ajouter Vente restaurant')

    def test_admin_restaurantsale_add_can_create_empty_sale_record(self):
        response = self.client.post(
            reverse('admin:restaurant_restaurantsale_add'),
            {
                'status': 'CLOTUREE',
                'notes': 'Saisie admin',
                '_save': 'Enregistrer',
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(RestaurantSale.objects.count(), 1)
        sale = RestaurantSale.objects.get()
        self.assertEqual(sale.total, Decimal('0.00'))
        self.assertEqual(sale.notes, 'Saisie admin')

    def test_admin_restaurantpayment_add_generates_transaction_id(self):
        sale = RestaurantSale.objects.create(total=Decimal('1500.00'))

        response = self.client.post(
            reverse('admin:restaurant_restaurantpayment_add'),
            {
                'sale': str(sale.id),
                'method': 'ESP',
                'amount': '1500.00',
                'phone_number': '770000000',
                '_save': 'Enregistrer',
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        payment = RestaurantPayment.objects.get(sale=sale)
        self.assertTrue(payment.transaction_id)
        self.assertIn('RTP-', payment.transaction_id)
