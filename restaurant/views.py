from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse

from vendeurs.models import CaisseSession, Vendeur, VentesVendeur

from ventes.models import PaymentMethod

from .models import (
    RestaurantCategory,
    RestaurantPayment,
    RestaurantProduct,
    RestaurantSale,
    RestaurantSaleItem,
    RestaurantTable,
)


def _get_restaurant_cart(session):
    return session.setdefault('restaurant_pos_cart', {})


def _set_restaurant_cart(session, cart):
    session['restaurant_pos_cart'] = cart
    session.modified = True


def _cart_total(cart):
    total = Decimal('0.00')
    for item in cart.values():
        total += Decimal(str(item['price'])) * item['quantity']
    return total


def _get_vendeur_and_caisse(request):
    vendeur = None
    caisse_active = None
    vendeur_id = request.session.get('vendeur_id')

    if vendeur_id:
        try:
            vendeur = Vendeur.objects.get(id=vendeur_id)
            caisse_active = CaisseSession.objects.filter(vendeur=vendeur, statut='ouverte').first()
        except Vendeur.DoesNotExist:
            request.session.pop('vendeur_id', None)

    return vendeur, caisse_active


def restaurant_pos_view(request):
    cart = _get_restaurant_cart(request.session)
    vendeur, caisse_active = _get_vendeur_and_caisse(request)
    message = None
    selected_category = request.GET.get('category', '').strip()
    selected_table = ''

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'add':
            if not caisse_active:
                message = 'Aucune caisse ouverte. Ouvrez une caisse pour commencer une vente restaurant.'
            else:
                product_id = request.POST.get('product_id', '').strip()
                try:
                    quantity = int(request.POST.get('quantity', '1'))
                except (TypeError, ValueError):
                    quantity = 1

                if quantity < 1:
                    quantity = 1

                try:
                    product = RestaurantProduct.objects.get(pk=product_id, actif=True)
                except RestaurantProduct.DoesNotExist:
                    message = 'Produit restaurant introuvable ou inactif.'
                else:
                    key = str(product.id)
                    item = cart.get(
                        key,
                        {
                            'name': product.name,
                            'price': str(product.price),
                            'quantity': 0,
                            'image_url': product.image.url if product.image else '',
                        },
                    )
                    item['quantity'] += quantity
                    cart[key] = item
                    _set_restaurant_cart(request.session, cart)
                    message = f'{product.name} x{quantity} ajouté au panier restaurant.'

        elif action == 'remove':
            key = request.POST.get('key')
            if key in cart:
                cart.pop(key)
                _set_restaurant_cart(request.session, cart)

        elif action == 'update':
            key = request.POST.get('key')
            try:
                quantity = int(request.POST.get('quantity', '1'))
            except (TypeError, ValueError):
                quantity = 1

            if key in cart:
                if quantity <= 0:
                    cart.pop(key)
                else:
                    cart[key]['quantity'] = quantity
                _set_restaurant_cart(request.session, cart)

        elif action == 'clear':
            cart = {}
            _set_restaurant_cart(request.session, cart)

        elif action == 'checkout':
            selected_table = request.POST.get('restaurant_table', '').strip()
            if not caisse_active:
                message = 'Aucune caisse ouverte. Ouvrez une caisse avant de valider une vente restaurant.'
            elif not cart:
                message = 'Le panier restaurant est vide.'
            else:
                total = _cart_total(cart)
                method = request.POST.get('payment_method', PaymentMethod.ESPECES)
                raw_amount = request.POST.get('payment_amount', str(total))

                try:
                    amount = Decimal(raw_amount)
                except (InvalidOperation, TypeError):
                    amount = total

                table_obj = None
                if selected_table:
                    try:
                        table_obj = RestaurantTable.objects.get(pk=selected_table, actif=True)
                    except RestaurantTable.DoesNotExist:
                        message = 'Table restaurant invalide ou inactive.'

                if message:
                    categories = RestaurantCategory.objects.filter(actif=True).order_by('ordre', 'name')
                    products = RestaurantProduct.objects.filter(actif=True).select_related('category').order_by('category__ordre', 'ordre', 'name')
                    if selected_category:
                        products = products.filter(category_id=selected_category)

                    for item in cart.values():
                        item['total'] = float(Decimal(str(item['price'])) * item['quantity'])

                    context = {
                        'vendeur': vendeur,
                        'caisse_active': caisse_active,
                        'categories': categories,
                        'selected_category': selected_category,
                        'products': products,
                        'cart': cart,
                        'total': total,
                        'payment_methods': PaymentMethod.choices,
                        'message': message,
                        'done': False,
                        'last_sale_id': request.session.get('restaurant_last_sale_id'),
                        'restaurant_tables': RestaurantTable.objects.filter(actif=True).order_by('name'),
                        'selected_table': selected_table,
                    }
                    return render(request, 'restaurant/pos.html', context)

                with transaction.atomic():
                    sale = RestaurantSale.objects.create(
                        vendeur=vendeur,
                        caisse_session=caisse_active,
                        table=table_obj,
                        total=total,
                        status='CLOTUREE',
                        notes=request.POST.get('notes', ''),
                    )

                    total_articles = 0
                    for key, item in cart.items():
                        try:
                            product = RestaurantProduct.objects.get(pk=int(key))
                        except RestaurantProduct.DoesNotExist:
                            continue

                        quantity = int(item['quantity'])
                        total_articles += quantity
                        RestaurantSaleItem.objects.create(
                            sale=sale,
                            product=product,
                            quantity=quantity,
                            price=Decimal(str(item['price'])),
                        )

                    payment_data = {
                        'sale': sale,
                        'method': method,
                        'amount': amount,
                    }

                    if method == PaymentMethod.ORANGE_MONEY:
                        payment_data['phone_number'] = request.POST.get('payment_phone_om')
                    elif method == PaymentMethod.WAVE:
                        payment_data['phone_number'] = request.POST.get('payment_phone_wave')
                        payment_data['transaction_id'] = request.POST.get('payment_wave_transaction_id')

                    RestaurantPayment.objects.create(**payment_data)

                    if vendeur:
                        paiement_mapping = {
                            PaymentMethod.ESPECES: 'especes',
                            PaymentMethod.CB: 'carte',
                            PaymentMethod.CHEQUE: 'cheque',
                            PaymentMethod.ORANGE_MONEY: 'especes',
                            PaymentMethod.WAVE: 'especes',
                            PaymentMethod.MIXTE: 'especes',
                        }

                        VentesVendeur.objects.create(
                            vendeur=vendeur,
                            caisse_session=caisse_active,
                            montant=total,
                            nombre_articles=total_articles,
                            moyen_paiement=paiement_mapping.get(method, 'especes'),
                        )

                request.session['restaurant_pos_cart'] = {}
                request.session['restaurant_last_sale_id'] = sale.id
                return redirect(reverse('restaurant:pos') + '?success=1')

    categories = RestaurantCategory.objects.filter(actif=True).order_by('ordre', 'name')
    products = RestaurantProduct.objects.filter(actif=True).select_related('category').order_by('category__ordre', 'ordre', 'name')
    restaurant_tables = RestaurantTable.objects.filter(actif=True).order_by('name')

    if selected_category:
        products = products.filter(category_id=selected_category)

    total = _cart_total(cart)

    for item in cart.values():
        item['total'] = float(Decimal(str(item['price'])) * item['quantity'])

    last_sale_id = request.session.get('restaurant_last_sale_id')

    context = {
        'vendeur': vendeur,
        'caisse_active': caisse_active,
        'categories': categories,
        'selected_category': selected_category,
        'products': products,
        'cart': cart,
        'total': total,
        'payment_methods': PaymentMethod.choices,
        'restaurant_tables': restaurant_tables,
        'selected_table': selected_table,
        'message': message,
        'done': request.GET.get('success') == '1',
        'last_sale_id': last_sale_id,
    }

    if request.GET.get('success') == '1':
        request.session.pop('restaurant_last_sale_id', None)

    return render(request, 'restaurant/pos.html', context)


def print_receipt(request, sale_id):
    sale = get_object_or_404(RestaurantSale.objects.select_related('vendeur'), id=sale_id)
    items = sale.items.select_related('product').all()
    payment = sale.payments.first()

    context = {
        'sale': sale,
        'items': items,
        'payment': payment,
    }

    html_content = render_to_string('restaurant/receipt.html', context)
    response = HttpResponse(html_content)
    response['Content-Type'] = 'text/html; charset=utf-8'
    response['Content-Disposition'] = f'inline; filename="ticket_restaurant_{sale.reference}.html"'
    return response
