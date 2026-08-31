from django.urls import path
from . import views

app_name = 'exports'

urlpatterns = [
    path('', views.export_dashboard, name='dashboard'),
    path('produits/', views.export_products_excel, name='products_excel'),
    path('stock/', views.export_stock_excel, name='stock_excel'),
    path('ventes/', views.export_sales_csv, name='sales_csv'),
]
