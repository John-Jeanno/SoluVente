from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Sale, SaleItem


@receiver(post_save, sender=Sale)
def apply_loyalty_points(sender, instance: Sale, created, **kwargs):
    """Crée des points de fidélité sur le client après une vente."""
    if not created:
        return

    customer = instance.customer
    
    # Ne traiter que si un client est associé à la vente
    if customer is None:
        return
    
    # 1 point par euro dépensé
    points = int(instance.total)
    customer.points = (customer.points or 0) + points

    # Palier de niveau simple
    if customer.points >= 2000:
        customer.tier = 'PLATINE'
    elif customer.points >= 1000:
        customer.tier = 'OR'
    elif customer.points >= 500:
        customer.tier = 'ARGENT'
    else:
        customer.tier = 'STANDARD'

    customer.save()


@receiver(post_save, sender=SaleItem)
def decrement_stock_on_sale(sender, instance: SaleItem, created, **kwargs):
    """Décrémente automatiquement le stock lors d'une vente."""
    if not created:
        return

    from inventaire.models import Stock

    # Trouver le stock disponible pour ce produit
    # On prend le premier stock trouvé (peut être amélioré pour gérer plusieurs entrepôts)
    stock = Stock.objects.filter(product=instance.product).first()

    if stock:
        # Décrémenter la quantité
        stock.quantite -= instance.quantity
        stock.save()

        # Créer un mouvement de stock pour tracer la vente
        from inventaire.models import MouvementStock
        MouvementStock.objects.create(
            product=instance.product,
            quantité=-instance.quantity,  # Quantité négative pour une vente
            type='VENTE',
            commentaire=f'Vente #{instance.sale.id}'
        )
