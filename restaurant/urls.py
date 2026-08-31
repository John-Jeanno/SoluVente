from django.urls import path

from . import views


app_name = 'restaurant'


urlpatterns = [
    path('', views.restaurant_pos_view, name='index'),
    path('pos/', views.restaurant_pos_view, name='pos'),
    path('print_receipt/<int:sale_id>/', views.print_receipt, name='print_receipt'),
]
