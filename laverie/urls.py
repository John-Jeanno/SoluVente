from django.urls import path

from . import views

app_name = 'laverie'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('rapport-laveurs/', views.rapport_laveurs, name='rapport_laveurs'),
]