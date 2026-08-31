from django.urls import path
from . import views

app_name = 'achats'

urlpatterns = [
    path('purchase-order/<int:pk>/print/', views.purchase_order_print, name='purchase_order_print'),
    path('reception/<int:pk>/print/', views.reception_print, name='reception_print'),
    path('supplier-invoice/<int:pk>/print/', views.supplier_invoice_print, name='supplier_invoice_print'),
]
