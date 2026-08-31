from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from inventaire.models import Product, Category, Stock
from ventes.models import Sale, SaleItem
from clients.models import Customer, LoyaltyCard
from achats.models import Supplier, PurchaseOrder
from .serializers import (
    ProductSerializer, CategorySerializer, StockSerializer,
    SaleSerializer, SaleItemSerializer, CustomerSerializer, LoyaltyCardSerializer,
    SupplierSerializer, PurchaseOrderSerializer
)


# ===== INVENTAIRE =====
class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """API pour les produits"""
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    search_fields = ['name', 'barcode']
    filterset_fields = ['category']
    
    @action(detail=True, methods=['get'])
    def stock(self, request, pk=None):
        """Récupérer le stock pour un produit"""
        product = self.get_object()
        stocks = Stock.objects.filter(product=product)
        serializer = StockSerializer(stocks, many=True)
        return Response(serializer.data)


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """API pour les catégories"""
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class StockViewSet(viewsets.ReadOnlyModelViewSet):
    """API pour le stock"""
    queryset = Stock.objects.all()
    serializer_class = StockSerializer
    filterset_fields = ['product', 'entrepot']


# ===== VENTES =====
class SaleViewSet(viewsets.ReadOnlyModelViewSet):
    """API pour les ventes"""
    queryset = Sale.objects.all()
    serializer_class = SaleSerializer
    filterset_fields = ['customer', 'status']
    ordering_fields = ['date', 'total']
    
    @action(detail=False, methods=['get'])
    def today(self, request):
        """Ventes du jour"""
        from datetime import date
        today_sales = Sale.objects.filter(date=date.today())
        serializer = self.get_serializer(today_sales, many=True)
        return Response(serializer.data)


# ===== CLIENTS =====
class CustomerViewSet(viewsets.ReadOnlyModelViewSet):
    """API pour les clients"""
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    search_fields = ['name', 'email', 'phone']
    filterset_fields = ['tier']


class LoyaltyCardViewSet(viewsets.ReadOnlyModelViewSet):
    """API pour les cartes de fidélité"""
    queryset = LoyaltyCard.objects.all()
    serializer_class = LoyaltyCardSerializer
    filterset_fields = ['customer']


# ===== ACHATS =====
class SupplierViewSet(viewsets.ReadOnlyModelViewSet):
    """API pour les fournisseurs"""
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    search_fields = ['name', 'email']


class PurchaseOrderViewSet(viewsets.ReadOnlyModelViewSet):
    """API pour les commandes fournisseur"""
    queryset = PurchaseOrder.objects.all()
    serializer_class = PurchaseOrderSerializer
    filterset_fields = ['supplier', 'status']
    ordering_fields = ['date']
