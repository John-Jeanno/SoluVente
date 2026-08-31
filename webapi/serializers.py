from rest_framework import serializers
from inventaire.models import Product, Category, Stock
from ventes.models import Sale, SaleItem
from clients.models import Customer, LoyaltyCard
from achats.models import Supplier, PurchaseOrder


# ===== INVENTAIRE =====
class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    
    class Meta:
        model = Product
        fields = ['id', 'name', 'price', 'stock_minimum', 'barcode', 'category', 'category_name']


class StockSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    
    class Meta:
        model = Stock
        fields = '__all__'


# ===== VENTES =====
class SaleItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    
    class Meta:
        model = SaleItem
        fields = ['id', 'product', 'product_name', 'quantity', 'price']


class SaleSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(source='saleitem_set', many=True, read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    
    class Meta:
        model = Sale
        fields = ['id', 'customer', 'customer_name', 'date', 'total', 'status', 'items']


# ===== CLIENTS =====
class LoyaltyCardSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    
    class Meta:
        model = LoyaltyCard
        fields = ['card_number', 'customer', 'customer_name', 'qr_code']


class CustomerSerializer(serializers.ModelSerializer):
    loyalty_card = LoyaltyCardSerializer(read_only=True)
    
    class Meta:
        model = Customer
        fields = ['id', 'name', 'email', 'phone', 'tier', 'points', 'notes', 'loyalty_card']


# ===== ACHATS =====
class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = ['id', 'name', 'email', 'phone', 'address', 'payment_terms']


class PurchaseOrderSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    
    class Meta:
        model = PurchaseOrder
        fields = ['id', 'supplier', 'supplier_name', 'date', 'status', 'notes']
