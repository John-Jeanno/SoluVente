from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse

from inventaire.models import Product
from clients.models import Customer, TierDiscount
from vendeurs.models import Vendeur, VentesVendeur, CaisseSession
from django.http import HttpResponse
from django.template.loader import render_to_string
from .models import Sale, SaleItem, Payment, PaymentMethod


def _get_cart(session):
    return session.setdefault('pos_cart', {})


def _set_cart(session, cart):
    session['pos_cart'] = cart
    session.modified = True


def _cart_total(cart):
    total = Decimal('0.00')
    for item in cart.values():
        total += Decimal(item['price']) * item['quantity']
    return total


def _max_sellable_quantity(product):
    # Une vente POS ne doit jamais faire descendre le stock en dessous (ou au niveau)
    # du seuil minimal configure sur le produit.
    return max(product.total_stock - product.stock_minimum, 0)


def _apply_tier_discount(total, customer):
    """Applique la remise selon le tier du client."""
    try:
        tier_discount = TierDiscount.objects.get(tier=customer.tier)
        discount_amount = total * (tier_discount.discount_percent / Decimal('100'))
        return total - discount_amount, tier_discount.discount_percent
    except TierDiscount.DoesNotExist:
        return total, Decimal('0.00')


def pos_view(request):
    cart = _get_cart(request.session)
    message = None
    customer = None
    applied_discount = Decimal('0.00')

    # Récupérer le vendeur et la session de caisse active
    vendeur = None
    caisse_active = None
    vendeur_id = request.session.get('vendeur_id')
    if vendeur_id:
        try:
            vendeur = Vendeur.objects.get(id=vendeur_id)
            caisse_active = CaisseSession.objects.filter(
                vendeur=vendeur,
                statut='ouverte'
            ).first()
        except Vendeur.DoesNotExist:
            request.session.pop('vendeur_id', None)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'select_customer':
            customer_id = request.POST.get('customer_id')
            if customer_id:
                try:
                    customer = Customer.objects.get(id=customer_id)
                    request.session['pos_customer_id'] = customer_id
                    message = f"Client sélectionné : {customer.name} ({customer.tier})"
                except Customer.DoesNotExist:
                    message = "Client introuvable."
            request.session.modified = True

        elif action == 'add':
            if not caisse_active:
                message = "Aucune caisse ouverte. Ouvrez une caisse pour commencer une vente."
            else:
                barcode = request.POST.get('barcode', '').strip()
                product_id = request.POST.get('product_id', '').strip()
                try:
                    quantity = int(request.POST.get('quantity', '1'))
                except (TypeError, ValueError):
                    quantity = 1

                if quantity < 1:
                    quantity = 1

                if not barcode and not product_id:
                    message = "Veuillez scanner un code-barres ou choisir un produit manuellement."
                else:
                    try:
                        if barcode:
                            product = Product.objects.get(barcode=barcode)
                        else:
                            product = Product.objects.get(pk=product_id)
                    except Product.DoesNotExist:
                        if barcode:
                            available_codes = Product.objects.values_list('barcode', flat=True).order_by('barcode')
                            codes_str = ', '.join(available_codes)
                            message = f"❌ Produit introuvable (code '{barcode}' invalide). Codes disponibles: {codes_str}"
                        else:
                            message = "❌ Produit manuel introuvable. Veuillez refaire la sélection."
                    else:
                        key = str(product.id)
                        current_quantity = cart.get(key, {}).get('quantity', 0)
                        max_sellable = _max_sellable_quantity(product)

                        if max_sellable <= 0:
                            message = (
                                f"❌ Vente bloquée pour {product.name}: stock minimal atteint "
                                f"({product.total_stock}/{product.stock_minimum})."
                            )
                        elif current_quantity + quantity > max_sellable:
                            remaining = max(max_sellable - current_quantity, 0)
                            message = (
                                f"❌ Quantité indisponible pour {product.name}. "
                                f"Maximum vendable: {remaining}."
                            )
                        else:
                            item = cart.get(key, {
                                'name': product.name,
                                'price': str(product.price),
                                'quantity': 0,
                                'total': 0,
                            })
                            item['quantity'] += quantity
                            item_price = Decimal(item['price'])
                            item['total'] = float(item_price * item['quantity'])
                            cart[key] = item
                            _set_cart(request.session, cart)
                            message = f"✅ {product.name} x{quantity} ajouté au panier"

        elif action == 'remove':
            key = request.POST.get('key')
            if key in cart:
                cart.pop(key)
                _set_cart(request.session, cart)

        elif action == 'update':
            key = request.POST.get('key')
            try:
                quantity = int(request.POST.get('quantity', 1))
                price = float(request.POST.get('price', 0))
                if quantity > 0 and price > 0 and key in cart:
                    product = Product.objects.filter(pk=int(key)).first()
                    if product is not None:
                        max_sellable = _max_sellable_quantity(product)
                        if max_sellable <= 0:
                            message = (
                                f"❌ Vente bloquée pour {product.name}: stock minimal atteint "
                                f"({product.total_stock}/{product.stock_minimum})."
                            )
                            raise ValueError('Stock minimum atteint')
                        if quantity > max_sellable:
                            message = (
                                f"❌ Quantité indisponible pour {product.name}. "
                                f"Maximum vendable: {max_sellable}."
                            )
                            raise ValueError('Quantité au-delà du maximum vendable')
                    item = cart[key]
                    item['quantity'] = quantity
                    item['price'] = price
                    item['total'] = float(price * quantity)
                    cart[key] = item
                    _set_cart(request.session, cart)
            except (ValueError, TypeError):
                pass

        elif action == 'clear':
            cart = {}
            _set_cart(request.session, cart)

        elif action == 'checkout':
            if not caisse_active:
                message = "Aucune caisse ouverte. Ouvrez une caisse avant de valider une vente."
            elif not cart:
                message = "Le panier est vide."
            else:
                # Revalidation au moment du checkout pour couvrir les changements de stock
                # intervenus apres l'ajout au panier.
                stock_guard_error = None
                for key, item in cart.items():
                    product = Product.objects.filter(pk=int(key)).first()
                    if product is None:
                        continue

                    max_sellable = _max_sellable_quantity(product)
                    if max_sellable <= 0:
                        stock_guard_error = (
                            f"❌ Vente bloquée pour {product.name}: stock minimal atteint "
                            f"({product.total_stock}/{product.stock_minimum})."
                        )
                        break

                    if item['quantity'] > max_sellable:
                        stock_guard_error = (
                            f"❌ Quantité indisponible pour {product.name}. "
                            f"Maximum vendable: {max_sellable}."
                        )
                        break

                if stock_guard_error:
                    message = stock_guard_error
                    total = _cart_total(cart)
                    if customer:
                        total, applied_discount = _apply_tier_discount(total, customer)
                    context = {
                        'cart': cart,
                        'total': total,
                        'customer': customer,
                        'applied_discount': applied_discount,
                        'customers': Customer.objects.all(),
                        'products': Product.objects.order_by('name', 'barcode'),
                        'payment_methods': PaymentMethod.choices,
                        'message': message,
                        'done': False,
                        'vendeur': vendeur,
                        'caisse_active': caisse_active,
                        'last_sale_id': request.session.get('last_sale_id'),
                    }
                    return render(request, 'ventes/pos.html', context)

                total = _cart_total(cart)
                customer = None
                applied_discount = Decimal('0.00')
                customer_id = request.session.get('pos_customer_id')
                
                if customer_id:
                    try:
                        customer = Customer.objects.get(pk=customer_id)
                        total, applied_discount = _apply_tier_discount(total, customer)
                    except Customer.DoesNotExist:
                        customer = None
                
                # Créer la vente
                sale = Sale.objects.create(
                    total=total,
                    customer=customer,
                    vendeur=vendeur,
                    status='CLOTUREE'
                )
                
                # Compter les articles pour VentesVendeur
                total_articles = sum(item['quantity'] for item in cart.values())
                
                # Ajouter les articles
                for key, item in cart.items():
                    try:
                        product = Product.objects.get(pk=int(key))
                        SaleItem.objects.create(
                            sale=sale,
                            product=product,
                            quantity=item['quantity'],
                            price=Decimal(item['price']),
                        )
                    except Product.DoesNotExist:
                        continue
                
                # Enregistrer le paiement
                method = request.POST.get('payment_method', 'ESP')
                amount = Decimal(request.POST.get('payment_amount', str(total)))
                
                payment_data = {
                    'sale': sale,
                    'method': method,
                    'amount': amount
                }
                
                # Ajouter les détails spécifiques selon le mode
                if method == 'OM':
                    payment_data['phone_number'] = request.POST.get('payment_phone_om')
                elif method == 'WAV':
                    payment_data['phone_number'] = request.POST.get('payment_phone_wave')
                
                Payment.objects.create(**payment_data)
                
                # Enregistrer dans VentesVendeur si vendeur connecté
                if vendeur:
                    # Mapper les codes de paiement
                    paiement_mapping = {
                        'ESP': 'especes',
                        'CB': 'carte',
                        'CHQ': 'cheque',
                        'OM': 'especes',  # Orange Money traité comme espèces
                        'WAV': 'especes'  # Wave traité comme espèces
                    }
                    moyen_paiement = paiement_mapping.get(method, 'especes')
                    
                    # Trouver la session de caisse active
                    caisse_active = CaisseSession.objects.filter(
                        vendeur=vendeur,
                        statut='ouverte'
                    ).first()
                    
                    VentesVendeur.objects.create(
                        vendeur=vendeur,
                        caisse_session=caisse_active,
                        montant=total,
                        nombre_articles=total_articles,
                        moyen_paiement=moyen_paiement
                    )
                
                # Vider la session et rediriger
                request.session['pos_cart'] = {}
                request.session.pop('pos_customer_id', None)
                # Au lieu de rediriger, on passe l'ID de la vente pour permettre l'impression
                request.session['last_sale_id'] = sale.id
                return redirect(reverse('ventes:pos') + '?success=1')

    # Récupérer le client sélectionné de la session
    customer_id = request.session.get('pos_customer_id')
    if customer_id:
        try:
            customer = Customer.objects.get(id=customer_id)
            total = _cart_total(cart)
            if customer:
                total, applied_discount = _apply_tier_discount(total, customer)
        except Customer.DoesNotExist:
            customer = None

    total = _cart_total(cart) if not customer else total
    customers = Customer.objects.all()
    products = Product.objects.order_by('name', 'barcode')
    
    # Ajouter le prix total pour chaque article du panier
    for key, item in cart.items():
        item_price = Decimal(item['price'])
        item_total = item_price * item['quantity']
        item['total'] = float(item_total)
    
    # Récupérer le vendeur depuis la session
    vendeur = None
    vendeur_id = request.session.get('vendeur_id')
    if vendeur_id:
        try:
            vendeur = Vendeur.objects.get(id=vendeur_id)
        except Vendeur.DoesNotExist:
            vendeur = None
    
    last_sale_id = request.session.get('last_sale_id')

    context = {
        'cart': cart,
        'total': total,
        'customer': customer,
        'applied_discount': applied_discount,
        'customers': customers,
        'products': products,
        'payment_methods': PaymentMethod.choices,
        'message': message,
        'done': request.GET.get('success') == '1',
        'vendeur': vendeur,
        'caisse_active': caisse_active,
        'last_sale_id': last_sale_id,
    }
    
    # Nettoyer last_sale_id après l'avoir utilisé
    if request.GET.get('success') == '1':
        request.session.pop('last_sale_id', None)
    
    return render(request, 'ventes/pos.html', context)


def loyalty_card_view(request, card_number):
    """Affiche la carte de fidélité avec QR code."""
    from clients.models import LoyaltyCard
    
    loyalty_card = get_object_or_404(LoyaltyCard, card_number=card_number)
    customer = loyalty_card.customer
    
    context = {
        'loyalty_card': loyalty_card,
        'customer': customer,
    }
    return render(request, 'ventes/loyalty_card.html', context)


def loyalty_reports_view(request):
    """Affiche les rapports de fidélisation."""
    from django.db.models import Avg, Count, Sum, Max
    from datetime import timedelta
    from django.utils import timezone
    
    # Panier moyen par tier
    by_tier = {}
    for tier_name in ['STANDARD', 'ARGENT', 'OR', 'PLATINE']:
        avg_sale = Sale.objects.filter(customer__tier=tier_name).aggregate(Avg('total'))['total__avg'] or 0
        by_tier[tier_name] = avg_sale
    
    # Clients inactifs (sans achats depuis 30 jours)
    thirty_days_ago = timezone.now() - timedelta(days=30)
    inactive = Customer.objects.filter(sale__isnull=True) | Customer.objects.filter(sale__date__lt=thirty_days_ago)
    inactive_count = inactive.distinct().count()
    
    # Fréquence d'achat (moyenne)
    freq_avg = Sale.objects.values('customer').annotate(count=Count('id')).aggregate(Avg('count'))['count__avg'] or 0
    
    # Total ventes par tier
    sales_by_tier = {}
    for tier_name in ['STANDARD', 'ARGENT', 'OR', 'PLATINE']:
        total = Sale.objects.filter(customer__tier=tier_name).aggregate(Sum('total'))['total__sum'] or 0
        sales_by_tier[tier_name] = total
    
    context = {
        'by_tier': by_tier,
        'inactive_count': inactive_count,
        'freq_avg': round(freq_avg, 2),
        'sales_by_tier': sales_by_tier,
    }
    return render(request, 'ventes/loyalty_reports.html', context)


def print_receipt(request, sale_id):
    """Génère un ticket de caisse pour impression."""
    # Pour la sécurité, on pourrait vérifier que la vente a été faite récemment
    # ou que l'utilisateur est connecté, mais pour l'instant on permet l'accès
    sale = get_object_or_404(Sale, id=sale_id)
    items = SaleItem.objects.filter(sale=sale)
    payment = Payment.objects.filter(sale=sale).first()
    
    context = {
        'sale': sale,
        'items': items,
        'payment': payment,
        'payment_method_label': dict(PaymentMethod.choices).get(payment.method, payment.method) if payment else 'N/A',
    }
    
    # Générer le HTML du ticket
    html_content = render_to_string('ventes/receipt.html', context)
    
    # Retourner le HTML avec des styles d'impression
    response = HttpResponse(html_content, content_type='text/html')
    response['Content-Disposition'] = f'inline; filename="ticket_{sale.id}.html"'
    # Evite l'utilisation d'une ancienne version du ticket dans le cache navigateur.
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0, private'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    return response
