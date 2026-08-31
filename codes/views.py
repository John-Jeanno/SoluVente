from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.views import View
from django.contrib import messages
from codes.models import BarcodeEAN13, BarcodeLabel
from inventaire.models import Product
from datetime import datetime
import barcode
from barcode.writer import ImageWriter
from io import BytesIO


def barcode_list(request):
    """Liste de tous les codes-barres"""
    barcodes = BarcodeEAN13.objects.all().select_related('product')
    context = {
        'barcodes': barcodes,
    }
    return render(request, 'codes/barcode_list.html', context)


def barcode_detail(request, barcode_id):
    """Détail d'un code-barres avec ses étiquettes"""
    barcode_obj = get_object_or_404(BarcodeEAN13, id=barcode_id)
    labels = barcode_obj.barcodelabel_set.all()
    context = {
        'barcode': barcode_obj,
        'labels': labels,
    }
    return render(request, 'codes/barcode_detail.html', context)


def barcode_image(request, barcode_id):
    """Générer et afficher l'image du code-barres"""
    barcode_obj = get_object_or_404(BarcodeEAN13, id=barcode_id)
    
    # Créer le code-barres
    ean = barcode.get_barcode_class('ean13')
    barcode_instance = ean(barcode_obj.ean13_code, writer=ImageWriter())
    
    # Créer une image en mémoire
    image_buffer = BytesIO()
    barcode_instance.write(image_buffer, {'format': 'png'})
    image_buffer.seek(0)
    
    # Retourner l'image
    return HttpResponse(image_buffer.getvalue(), content_type='image/png')


def generate_label(request, barcode_id):
    """Générer une étiquette à partir d'un code-barres"""
    if request.method == 'POST':
        barcode_obj = get_object_or_404(BarcodeEAN13, id=barcode_id)
        quantity = int(request.POST.get('quantity', 1))
        label_format = request.POST.get('label_format', 'A4_4')
        
        # Créer l'étiquette
        label = BarcodeLabel.objects.create(
            barcode=barcode_obj,
            quantity=quantity,
            label_format=label_format
        )
        
        messages.success(request, f'Étiquette créée avec succès ({quantity}x {label_format})')
        return redirect('codes:barcode_detail', barcode_id=barcode_id)
    
    barcode_obj = get_object_or_404(BarcodeEAN13, id=barcode_id)
    context = {
        'barcode': barcode_obj,
        'formats': [
            ('A4_4', '4 par page (A4)'),
            ('A4_6', '6 par page (A4)'),
            ('A4_8', '8 par page (A4)'),
            ('ROLL', 'Rouleau continu'),
        ]
    }
    return render(request, 'codes/generate_label.html', context)


def print_labels(request, label_id):
    """Afficher l'étiquette pour l'impression"""
    label = get_object_or_404(BarcodeLabel, id=label_id)
    context = {
        'label': label,
        'position': 1,
    }
    return render(request, 'codes/print_label.html', context)

