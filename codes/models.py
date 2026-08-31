from django.db import models
from inventaire.models import Product
import random


class BarcodeEAN13(models.Model):
    """Gestion des codes-barres EAN-13"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='ean13_codes', verbose_name="Produit")
    ean13_code = models.CharField(max_length=13, unique=True, verbose_name="Code EAN-13")
    generated_at = models.DateTimeField(auto_now_add=True, verbose_name="Généré le")
    
    class Meta:
        verbose_name = "Code EAN-13"
        verbose_name_plural = "Codes EAN-13"
        ordering = ['-generated_at']
    
    def __str__(self):
        return f"{self.ean13_code} - {self.product.name}"
    
    def save(self, *args, **kwargs):
        if not self.ean13_code:
            self.ean13_code = self.generate_ean13()
        super().save(*args, **kwargs)
    
    def generate_ean13(self):
        """Générer un code EAN-13 valide et unique"""
        while True:
            # Générer 12 chiffres aléatoires
            code = ''.join([str(random.randint(0, 9)) for _ in range(12)])
            
            # Calculer la clé de contrôle (checksum)
            total = 0
            for i, digit in enumerate(code):
                if i % 2 == 0:
                    total += int(digit) * 1
                else:
                    total += int(digit) * 3
            
            check_digit = (10 - (total % 10)) % 10
            ean13 = code + str(check_digit)
            
            # Vérifier l'unicité
            if not BarcodeEAN13.objects.filter(ean13_code=ean13).exists():
                return ean13


class BarcodeLabel(models.Model):
    """Modèle d'étiquette code-barres (pour impression)"""
    barcode = models.ForeignKey(BarcodeEAN13, on_delete=models.CASCADE, related_name='labels', verbose_name="Code-barres")
    quantity = models.IntegerField(default=1, verbose_name="Quantité d'étiquettes")
    label_format = models.CharField(
        max_length=20,
        choices=[("A4_4", "A4 4 étiquettes"), ("A4_6", "A4 6 étiquettes"), ("A4_8", "A4 8 étiquettes"), ("ROLL", "Continu 100x50")],
        default="A4_4",
        verbose_name="Format"
    )
    printed_at = models.DateTimeField(null=True, blank=True, verbose_name="Imprimé le")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Étiquette code-barres"
        verbose_name_plural = "Étiquettes code-barres"
    
    def __str__(self):
        return f"Étiquette {self.barcode.ean13_code} (x{self.quantity})"
