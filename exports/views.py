from django.shortcuts import render
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
import csv
from datetime import datetime
from decimal import Decimal

from inventaire.models import Product, Stock
from ventes.models import Sale, SaleItem
from clients.models import Customer
from tresorerie.models import CashFlow


def export_products_excel(request):
    """Exporter la liste des produits en Excel"""
    wb = Workbook()
    ws = wb.active
    ws.title = "Produits"
    
    # En-têtes
    headers = ['ID', 'Nom', 'Catégorie', 'Prix', 'Stock Minimum', 'Code-barres']
    ws.append(headers)
    
    # Styler les en-têtes
    header_fill = PatternFill(start_color="0B5ED7", end_color="0B5ED7", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
    
    # Ajouter les données
    for product in Product.objects.all():
        ws.append([
            product.id,
            product.name,
            product.category.name if product.category else '',
            str(product.price),
            product.stock_minimum,
            product.barcode or ''
        ])
    
    # Ajuster les largeurs
    ws.column_dimensions['A'].width = 8
    ws.column_dimensions['B'].width = 30
    ws.column_dimensions['C'].width = 20
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 15
    ws.column_dimensions['F'].width = 15
    
    # Préparer la réponse
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="produits_{datetime.now().strftime("%Y%m%d")}.xlsx"'
    wb.save(response)
    return response


def export_stock_excel(request):
    """Exporter l'inventaire en Excel"""
    wb = Workbook()
    ws = wb.active
    ws.title = "Stock"
    
    headers = ['Produit', 'Lieu de stockage', 'Quantité', 'Rayon']
    ws.append(headers)
    
    header_fill = PatternFill(start_color="0B5ED7", end_color="0B5ED7", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
    
    for stock in Stock.objects.all():
        ws.append([
            stock.product.name,
            stock.entrepot.name,
            stock.quantité,
            stock.rayon.name if stock.rayon else ''
        ])
    
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 20
    
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="stock_{datetime.now().strftime("%Y%m%d")}.xlsx"'
    wb.save(response)
    return response


def export_sales_csv(request):
    """Exporter les ventes en CSV"""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="ventes_{datetime.now().strftime("%Y%m%d")}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'Client', 'Date', 'Total', 'Statut'])
    
    for sale in Sale.objects.all():
        writer.writerow([
            sale.id,
            sale.customer.name if sale.customer else 'Anonyme',
            sale.date.strftime('%d/%m/%Y'),
            str(sale.total),
            sale.status
        ])
    
    return response


def export_dashboard(request):
    """Page d'accueil des exports"""
    context = {}
    return render(request, 'exports/export_home.html', context)
