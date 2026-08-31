from django import forms

from .models import Product


class ProductAdminForm(forms.ModelForm):
    purchase_price = forms.DecimalField(
        label="Prix d'achat",
        max_digits=10,
        decimal_places=2,
        required=False,
    )
    sale_price = forms.DecimalField(
        label="Prix de vente",
        max_digits=10,
        decimal_places=2,
        required=True,
    )

    class Meta:
        model = Product
        fields = ('name', 'barcode', 'category', 'purchase_price', 'sale_price', 'stock_minimum')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.sale_price is None and self.instance.price is not None:
            self.fields['sale_price'].initial = self.instance.price