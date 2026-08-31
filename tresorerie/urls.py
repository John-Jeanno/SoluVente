from django.urls import path
from . import views

urlpatterns = [
    path('tresorerie/', views.treasury_dashboard, name='tableau_bord_tresorerie'),
    path('tresorerie/rapport/', views.treasury_period_report, name='rapport_periode_tresorerie'),
    path('reconciliations/', views.reconciliation_list, name='reconciliation_list'),
]
