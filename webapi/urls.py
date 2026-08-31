from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'products', views.ProductViewSet, basename='product')
router.register(r'categories', views.CategoryViewSet, basename='category')
router.register(r'stock', views.StockViewSet, basename='stock')
router.register(r'sales', views.SaleViewSet, basename='sale')
router.register(r'customers', views.CustomerViewSet, basename='customer')
router.register(r'loyalty-cards', views.LoyaltyCardViewSet, basename='loyalty-card')
router.register(r'suppliers', views.SupplierViewSet, basename='supplier')
router.register(r'purchase-orders', views.PurchaseOrderViewSet, basename='purchase-order')

urlpatterns = [
    path('', include(router.urls)),
]
