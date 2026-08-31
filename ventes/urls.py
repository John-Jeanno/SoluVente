from django.urls import path
from . import views

app_name = 'ventes'

urlpatterns = [
    path('', views.pos_view, name='pos'),  # Route racine pour accéder au POS directement
    path('print_receipt/<int:sale_id>/', views.print_receipt, name='print_receipt'),
    path('loyalty/<str:card_number>/', views.loyalty_card_view, name='loyalty_card'),
    path('reports/loyalty/', views.loyalty_reports_view, name='loyalty_reports'),
]
