from django.urls import path

from . import views

app_name = 'gaz'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('pos/', views.pos, name='pos'),
    path('approvisionnements/', views.approvisionnements, name='approvisionnements'),
    path('rapport-journalier/', views.rapport_journalier_format_print, name='rapport_journalier_format_print'),
    path('api/format/<int:format_id>/', views.api_format_info, name='api_format_info'),
]