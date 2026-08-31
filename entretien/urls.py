from django.urls import path

from . import views

app_name = 'entretien'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('rapport-techniciens/', views.rapport_techniciens, name='rapport_techniciens'),
]
