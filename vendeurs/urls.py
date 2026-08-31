from django.urls import path
from . import views

urlpatterns = [
    # Login/Logout
    path('login/', views.vendeur_login, name='vendeur_login'),
    path('logout/', views.vendeur_logout, name='vendeur_logout'),
    
    # Dashboard et Caisse
    path('dashboard/', views.vendeur_dashboard, name='vendeur_dashboard'),
    path('caisse/ouverture/', views.caisse_ouverture, name='caisse_ouverture'),
    path('caisse/rapport/', views.rapport_caisse, name='rapport_caisse'),
    path('caisse/clôture/', views.caisse_clôture, name='caisse_clôture'),
    
    # Historique
    path('historique/', views.historique_ventes, name='historique_ventes'),
]
