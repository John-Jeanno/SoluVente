from django.urls import path

from . import views

app_name = 'grh'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('payroll/<int:pk>/bulletin.pdf', views.payroll_pdf, name='payroll_pdf'),
]
