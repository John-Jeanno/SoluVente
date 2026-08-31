from django.urls import path

from . import views

app_name = 'huile'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('pos/', views.pos, name='pos'),
    path('approvisionnements/', views.approvisionnements, name='approvisionnements'),
    path('rapport-journalier/', views.rapport_journalier_produit_print, name='rapport_journalier_produit_print'),
    path('api/produit/<int:produit_id>/', views.api_produit_info, name='api_produit_info'),
]