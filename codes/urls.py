from django.urls import path
from . import views

app_name = 'codes'

urlpatterns = [
    path('', views.barcode_list, name='barcode_list'),
    path('<int:barcode_id>/', views.barcode_detail, name='barcode_detail'),
    path('<int:barcode_id>/image/', views.barcode_image, name='barcode_image'),
    path('<int:barcode_id>/label/', views.generate_label, name='generate_label'),
    path('label/<int:label_id>/print/', views.print_labels, name='print_label'),
]
