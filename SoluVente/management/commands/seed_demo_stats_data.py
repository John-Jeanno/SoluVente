from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from achats.models import (
    PurchaseOrder,
    PurchaseOrderLine,
    Reception,
    ReorderRule,
    Supplier,
    SupplierInvoice,
    SupplierPayment,
)
from clients.models import Coupon, Customer, LoyaltyCard, Newsletter, TierDiscount
from codes.models import BarcodeEAN13, BarcodeLabel
from comptabilite.models import (
    Account,
    BankAccount,
    BankTransaction,
    Entry,
    Journal,
    TaxDeclaration,
    TaxRate,
)
from inventaire.models import Category, Entrepot, Lot, MouvementStock, Product, Rayon, Stock
from tresorerie.models import BankReconciliation, CashFlow, TreasuryForecast
from vendeurs.models import CaisseSession, Vendeur, VentesVendeur
from ventes.models import CreditNote, Payment, RealInvoice, Sale, SaleItem


class Command(BaseCommand):
    help = "Cree des donnees de demonstration coherentes pour afficher les statistiques"

    def handle(self, *args, **options):
        now = timezone.now()
        today = timezone.localdate()

        # Inventaire
        entrepot, _ = Entrepot.objects.get_or_create(name="Entrepot Central", defaults={"adresse": "Dakar"})
        rayon, _ = Rayon.objects.get_or_create(name="Rayon Principal", entrepot=entrepot)
        category_food, _ = Category.objects.get_or_create(name="Alimentaire")
        category_hygiene, _ = Category.objects.get_or_create(name="Hygiene")

        product_1, _ = Product.objects.get_or_create(
            name="Riz 5kg",
            defaults={"barcode": "SV100001", "category": category_food, "price": Decimal("8500.00"), "stock_minimum": 10},
        )
        product_2, _ = Product.objects.get_or_create(
            name="Huile 1L",
            defaults={"barcode": "SV100002", "category": category_food, "price": Decimal("2800.00"), "stock_minimum": 8},
        )
        product_3, _ = Product.objects.get_or_create(
            name="Savon",
            defaults={"barcode": "SV100003", "category": category_hygiene, "price": Decimal("900.00"), "stock_minimum": 15},
        )
        products = [product_1, product_2, product_3]

        for idx, product in enumerate(products, start=1):
            lot, _ = Lot.objects.get_or_create(
                product=product,
                numero=f"LOT-SV-{idx:03d}",
                defaults={"quantite": 150 + idx * 20, "date_expiration": today + timedelta(days=365)},
            )
            Stock.objects.get_or_create(
                product=product,
                entrepot=entrepot,
                rayon=rayon,
                defaults={"quantite": lot.quantite},
            )
            MouvementStock.objects.get_or_create(
                product=product,
                type="RECEPTION",
                commentaire="Seed demo stats",
                defaults={
                    "quantité": 15 + idx,
                    "source_entrepot": entrepot,
                    "destination_entrepot": entrepot,
                    "lot": lot,
                },
            )

        # Clients
        customer_1, _ = Customer.objects.get_or_create(
            email="fatou.demo@example.com",
            defaults={"name": "Fatou Ndiaye", "phone": "770000001", "tier": "OR", "points": 120},
        )
        customer_2, _ = Customer.objects.get_or_create(
            email="ibra.demo@example.com",
            defaults={"name": "Ibrahima Sarr", "phone": "770000002", "tier": "ARGENT", "points": 45},
        )

        Coupon.objects.get_or_create(
            code="PROMO10",
            defaults={
                "discount_percent": Decimal("10.00"),
                "valid_from": today - timedelta(days=10),
                "valid_to": today + timedelta(days=25),
                "active": True,
            },
        )
        TierDiscount.objects.get_or_create(tier="OR", defaults={"discount_percent": Decimal("5.00")})
        loyalty, _ = LoyaltyCard.objects.get_or_create(
            customer=customer_1,
            defaults={"card_number": "CARD000001", "qr_code": "https://soluvente.local/loyalty/CARD000001"},
        )
        newsletter, _ = Newsletter.objects.get_or_create(
            name="Offres de la semaine",
            defaults={
                "description": "Newsletter de demonstration",
                "segment_tier": "OR",
                "subject": "Promotions SoluVente",
                "content": "Profitez de nos reductions de la semaine.",
            },
        )
        newsletter.recipients.set([customer_1, customer_2])

        # Vendeurs
        vendeur_1, created_v1 = Vendeur.objects.get_or_create(
            username="vendeur_demo_1",
            defaults={
                "firstname": "Awa",
                "lastname": "Ba",
                "email": "awa.demo@example.com",
                "phone": "771111111",
                "commission_percent": Decimal("4.50"),
                "statut": "actif",
            },
        )
        if created_v1:
            vendeur_1.set_password("pass1234")
            vendeur_1.save(update_fields=["password_hash"])

        vendeur_2, created_v2 = Vendeur.objects.get_or_create(
            username="vendeur_demo_2",
            defaults={
                "firstname": "Moussa",
                "lastname": "Diallo",
                "email": "moussa.demo@example.com",
                "phone": "772222222",
                "commission_percent": Decimal("5.00"),
                "statut": "actif",
            },
        )
        if created_v2:
            vendeur_2.set_password("pass1234")
            vendeur_2.save(update_fields=["password_hash"])

        caisse_1, _ = CaisseSession.objects.get_or_create(
            vendeur=vendeur_1,
            statut="ouverte",
            defaults={"montant_ouverture": Decimal("50000.00"), "notes_ouverture": "Session demo"},
        )

        # Ventes
        sale_1, _ = Sale.objects.get_or_create(
            customer=customer_1,
            vendeur=vendeur_1,
            total=Decimal("19600.00"),
            status="FERMEE",
        )
        sale_2, _ = Sale.objects.get_or_create(
            customer=customer_2,
            vendeur=vendeur_2,
            total=Decimal("11200.00"),
            status="OUVERTE",
        )

        SaleItem.objects.get_or_create(sale=sale_1, product=product_1, defaults={"quantity": 2, "price": Decimal("8500.00")})
        SaleItem.objects.get_or_create(sale=sale_1, product=product_2, defaults={"quantity": 1, "price": Decimal("2600.00")})
        SaleItem.objects.get_or_create(sale=sale_2, product=product_2, defaults={"quantity": 3, "price": Decimal("2800.00")})
        SaleItem.objects.get_or_create(sale=sale_2, product=product_3, defaults={"quantity": 2, "price": Decimal("1400.00")})

        Payment.objects.get_or_create(sale=sale_1, method="ESP", defaults={"amount": Decimal("19600.00")})
        Payment.objects.get_or_create(sale=sale_2, method="OM", defaults={"amount": Decimal("11200.00"), "phone_number": "770000009"})
        RealInvoice.objects.get_or_create(sale=sale_1)
        CreditNote.objects.get_or_create(sale=sale_2, defaults={"amount": Decimal("1200.00")})

        VentesVendeur.objects.get_or_create(
            vendeur=vendeur_1,
            caisse_session=caisse_1,
            montant=Decimal("19600.00"),
            defaults={"nombre_articles": 3, "moyen_paiement": "especes"},
        )

        # Achats
        supplier, _ = Supplier.objects.get_or_create(
            name="Fournisseur Demo",
            defaults={"email": "fournisseur.demo@example.com", "phone": "780000111", "address": "Dakar", "payment_terms": "30 jours"},
        )
        po, _ = PurchaseOrder.objects.get_or_create(supplier=supplier, status="RECEIVED", defaults={"notes": "Commande demo"})
        PurchaseOrderLine.objects.get_or_create(
            order=po,
            product=product_1,
            defaults={"quantity": 25, "unit_price": Decimal("7600.00"), "received_quantity": 25},
        )
        Reception.objects.get_or_create(order=po, defaults={"notes": "Reception complete"})
        invoice, _ = SupplierInvoice.objects.get_or_create(
            supplier=supplier,
            number="SUP-DEMO-001",
            defaults={
                "amount_ht": Decimal("190000.00"),
                "vat_rate": Decimal("18.00"),
                "due_date": today + timedelta(days=20),
                "order": po,
                "status": "pending",
            },
        )
        ReorderRule.objects.get_or_create(product=product_1, supplier=supplier, defaults={"threshold": 20, "target": 80})
        SupplierPayment.objects.get_or_create(
            supplier_invoice=invoice,
            method="VIR",
            amount=Decimal("80000.00"),
            defaults={"reference": "PAY-DEMO-001"},
        )

        # Comptabilite
        account_sales, _ = Account.objects.get_or_create(code="701", defaults={"name": "Ventes de marchandises", "type": "produit"})
        account_cash, _ = Account.objects.get_or_create(code="531", defaults={"name": "Caisse", "type": "actif"})
        journal_ve, _ = Journal.objects.get_or_create(code="VE", defaults={"name": "Journal ventes"})

        Entry.objects.get_or_create(
            journal=journal_ve,
            date=today,
            reference="VE-DEMO-001",
            account=account_cash,
            label="Encaissement vente demo",
            defaults={"debit": Decimal("19600.00"), "credit": Decimal("0.00")},
        )
        Entry.objects.get_or_create(
            journal=journal_ve,
            date=today,
            reference="VE-DEMO-001",
            account=account_sales,
            label="Vente demo",
            defaults={"debit": Decimal("0.00"), "credit": Decimal("19600.00")},
        )

        bank_account, _ = BankAccount.objects.get_or_create(
            name="Compte principal",
            bank_name="CBAO",
            defaults={"iban": "SN00DEMO0000000001"},
        )
        txn_1, _ = BankTransaction.objects.get_or_create(
            bank_account=bank_account,
            date=today,
            description="Depot ventes",
            amount=Decimal("150000.00"),
            defaults={"reconciled": True},
        )
        txn_2, _ = BankTransaction.objects.get_or_create(
            bank_account=bank_account,
            date=today - timedelta(days=1),
            description="Paiement fournisseur",
            amount=Decimal("-50000.00"),
            defaults={"reconciled": False},
        )

        TaxRate.objects.get_or_create(name="TVA 18%", defaults={"rate": Decimal("18.00")})
        TaxDeclaration.objects.get_or_create(
            period_start=today.replace(day=1),
            period_end=today,
            defaults={"total_sales": Decimal("300000.00"), "total_tax": Decimal("54000.00")},
        )

        # Tresorerie
        cashflow_1, _ = CashFlow.objects.get_or_create(
            type="ENCAISSEMENT",
            amount=Decimal("150000.00"),
            date=today,
            description="Encaissement global",
            bank_account=bank_account,
            defaults={"reference": "CF-DEMO-001"},
        )
        cashflow_2, _ = CashFlow.objects.get_or_create(
            type="DECAISSEMENT",
            amount=Decimal("50000.00"),
            date=today - timedelta(days=1),
            description="Reglement fournisseur",
            bank_account=bank_account,
            defaults={"reference": "CF-DEMO-002"},
        )

        reconciliation, _ = BankReconciliation.objects.get_or_create(
            bank_account=bank_account,
            statement_date=today,
            defaults={
                "statement_balance": Decimal("100000.00"),
                "system_balance": Decimal("100000.00"),
                "difference": Decimal("0.00"),
                "is_reconciled": True,
                "notes": "Rapprochement demo",
            },
        )
        reconciliation.reconciled_transactions.set([txn_1, txn_2])

        TreasuryForecast.objects.get_or_create(
            bank_account=bank_account,
            period_year=today.year,
            period_month=today.month,
            defaults={
                "projected_inflows": Decimal("260000.00"),
                "projected_outflows": Decimal("180000.00"),
                "projected_balance": Decimal("180000.00"),
                "confidence": "HAUTE",
                "notes": "Projection demo",
            },
        )

        # Codes
        barcode_1, _ = BarcodeEAN13.objects.get_or_create(product=product_1, defaults={"ean13_code": "1234567890128"})
        barcode_2, _ = BarcodeEAN13.objects.get_or_create(product=product_2, defaults={"ean13_code": "1234567890135"})
        BarcodeLabel.objects.get_or_create(barcode=barcode_1, defaults={"quantity": 6, "label_format": "A4_6"})
        BarcodeLabel.objects.get_or_create(barcode=barcode_2, defaults={"quantity": 4, "label_format": "A4_4"})

        # Resume
        summary = {
            "Inventaire": {
                "Entrepot": Entrepot.objects.count(),
                "Rayon": Rayon.objects.count(),
                "Categorie": Category.objects.count(),
                "Produit": Product.objects.count(),
                "Lot": Lot.objects.count(),
                "Stock": Stock.objects.count(),
                "MouvementStock": MouvementStock.objects.count(),
            },
            "Clients": {
                "Customer": Customer.objects.count(),
                "Coupon": Coupon.objects.count(),
                "LoyaltyCard": LoyaltyCard.objects.count(),
                "TierDiscount": TierDiscount.objects.count(),
                "Newsletter": Newsletter.objects.count(),
            },
            "Ventes": {
                "Sale": Sale.objects.count(),
                "SaleItem": SaleItem.objects.count(),
                "Payment": Payment.objects.count(),
                "RealInvoice": RealInvoice.objects.count(),
                "CreditNote": CreditNote.objects.count(),
            },
            "Achats": {
                "Supplier": Supplier.objects.count(),
                "PurchaseOrder": PurchaseOrder.objects.count(),
                "PurchaseOrderLine": PurchaseOrderLine.objects.count(),
                "Reception": Reception.objects.count(),
                "SupplierInvoice": SupplierInvoice.objects.count(),
                "ReorderRule": ReorderRule.objects.count(),
                "SupplierPayment": SupplierPayment.objects.count(),
            },
            "Comptabilite": {
                "Account": Account.objects.count(),
                "Journal": Journal.objects.count(),
                "Entry": Entry.objects.count(),
                "BankAccount": BankAccount.objects.count(),
                "BankTransaction": BankTransaction.objects.count(),
                "TaxRate": TaxRate.objects.count(),
                "TaxDeclaration": TaxDeclaration.objects.count(),
            },
            "Tresorerie": {
                "CashFlow": CashFlow.objects.count(),
                "BankReconciliation": BankReconciliation.objects.count(),
                "TreasuryForecast": TreasuryForecast.objects.count(),
            },
            "Codes": {
                "BarcodeEAN13": BarcodeEAN13.objects.count(),
                "BarcodeLabel": BarcodeLabel.objects.count(),
            },
            "Vendeurs": {
                "Vendeur": Vendeur.objects.count(),
                "CaisseSession": CaisseSession.objects.count(),
                "VentesVendeur": VentesVendeur.objects.count(),
            },
        }

        self.stdout.write(self.style.SUCCESS("Donnees de demonstration creees/mises a jour."))
        for app_name, counts in summary.items():
            self.stdout.write(f"\\n[{app_name}]")
            for model_name, value in counts.items():
                self.stdout.write(f"- {model_name}: {value}")
