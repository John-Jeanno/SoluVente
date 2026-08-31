from django.urls import path
from . import views

app_name = 'comptabilite'

urlpatterns = [
    path('resultats/', views.accounting_results, name='accounting_results'),
    path('resume-mensuel/', views.accounting_monthly_summary, name='accounting_monthly_summary'),
]
