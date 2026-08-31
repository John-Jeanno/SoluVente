from django.shortcuts import render, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required

from .models import PurchaseOrder, Reception, SupplierInvoice


@staff_member_required
def purchase_order_print(request, pk):
    """Affiche et permet l'impression d'un bon de commande"""
    order = get_object_or_404(PurchaseOrder, pk=pk)
    context = {
        'order': order,
        'lines': order.lines.all(),
        'total': order.total_amount,
    }
    return render(request, 'achats/purchase_order_print.html', context)


@staff_member_required
def reception_print(request, pk):
    """Affiche et permet l'impression d'un bon de réception"""
    reception = get_object_or_404(Reception, pk=pk)
    context = {
        'reception': reception,
        'order': reception.order,
        'lines': reception.order.lines.all(),
    }
    return render(request, 'achats/reception_print.html', context)


@staff_member_required
def supplier_invoice_print(request, pk):
    """Affiche et permet l'impression d'une facture fournisseur"""
    invoice = get_object_or_404(SupplierInvoice, pk=pk)
    context = {
        'invoice': invoice,
        'supplier': invoice.supplier,
        'order': invoice.order,
    }
    return render(request, 'achats/supplier_invoice_print.html', context)
