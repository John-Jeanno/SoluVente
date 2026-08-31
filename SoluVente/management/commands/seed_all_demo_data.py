from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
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
from carburant.models import (
    Approvisionnement,
    Citerne,
    ModeReglement,
    Pompe,
    ReleveJournalier,
    TypeCarburant,
    VenteCarburant,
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
from gaz.models import (
    ApprovisionnementGaz,
    FormatBouteilleGaz,
    ModeReglement as ModeReglementGaz,
    ReleveJournalierGaz,
    TypeGaz,
    TypeOperationGaz,
    VenteGaz,
)
from huile.models import (
    ApprovisionnementHuile,
    ModeReglement as ModeReglementHuile,
    ProduitHuile,
    ReleveJournalierHuile,
    TypeHuile,
    VenteHuile,
)
from inventaire.models import Category, Entrepot, Lot, MouvementStock, Product, Rayon, Stock
from laverie.models import (
    CategorieVehicule,
    LavageVehicule,
    ProprietaireVehicule,
    TarifLavage,
    TypeServiceLavage,
    Vehicule,
)
from tresorerie.models import BankReconciliation, CashFlow, TreasuryForecast
from vendeurs.models import CaisseSession, Vendeur, VentesVendeur
from ventes.models import CreditNote, Payment, PaymentMethod, RealInvoice, Sale, SaleItem


class Command(BaseCommand):
    help = "Crée des données d'exemple cohérentes pour l'ensemble des applications métier."

    def add_arguments(self, parser):
        parser.add_argument(
            "--quiet",
            action="store_true",
            help="Réduit la sortie aux totaux finaux.",
        )

    def handle(self, *args, **options):
        self.quiet = options["quiet"]
        with transaction.atomic():
            data = self.seed_all()

        self.stdout.write(self.style.SUCCESS("Données d'exemple générées."))
        for label, value in data.items():
            self.stdout.write(f"- {label}: {value}")
        self.stdout.write("- applications sans modèles: api, exports, webapi")
        self.stdout.write("- modèle proxy ignoré: ventes.Invoice")

    def log(self, message):
        if not self.quiet:
            self.stdout.write(message)

    def seed_all(self):
        today = timezone.localdate()
        now = timezone.now()

        tier_discounts = self.seed_tier_discounts()
        coupons = self.seed_coupons(today)
        customers = self.seed_customers()
        newsletters = self.seed_newsletters(customers)
        loyalty_cards = self.seed_loyalty_cards(customers)

        accounts = self.seed_accounts()
        journals = self.seed_journals()
        tax_rates = self.seed_tax_rates()
        bank_accounts = self.seed_bank_accounts()
        entries = self.seed_entries(accounts, journals, today)
        bank_transactions = self.seed_bank_transactions(bank_accounts, today)
        tax_declarations = self.seed_tax_declarations(today)

        vendeurs = self.seed_vendeurs()
        caisse_sessions = self.seed_caisse_sessions(vendeurs)
        ventes_vendeur = self.seed_ventes_vendeur(vendeurs, caisse_sessions)

        entrepots = self.seed_entrepots()
        categories = self.seed_categories()
        rayons = self.seed_rayons(entrepots)
        products = self.seed_products(categories)
        lots = self.seed_lots(products, today)
        stocks = self.seed_stocks(products, entrepots, rayons)
        mouvements = self.seed_mouvements_stock(products, entrepots, lots)

        suppliers = self.seed_suppliers()
        purchase_orders = self.seed_purchase_orders(suppliers)
        order_lines = self.seed_purchase_order_lines(purchase_orders, products)
        receptions = self.seed_receptions(purchase_orders)
        supplier_invoices = self.seed_supplier_invoices(suppliers, purchase_orders, today)
        reorder_rules = self.seed_reorder_rules(products, suppliers)
        supplier_payments = self.seed_supplier_payments(supplier_invoices)

        barcodes = self.seed_barcodes(products)
        labels = self.seed_barcode_labels(barcodes)

        citernes = self.seed_citernes()
        pompes = self.seed_pompes(citernes)
        approvisionnements = self.seed_approvisionnements(citernes)
        ventes_carburant = self.seed_ventes_carburant(pompes, vendeurs)
        releves = self.seed_releves(pompes, ventes_carburant, today)

        formats_gaz = self.seed_formats_gaz()
        approvisionnements_gaz = self.seed_approvisionnements_gaz(formats_gaz)
        ventes_gaz = self.seed_ventes_gaz(formats_gaz, vendeurs)
        releves_gaz = self.seed_releves_gaz(formats_gaz, ventes_gaz, today)

        produits_huile = self.seed_produits_huile()
        approvisionnements_huile = self.seed_approvisionnements_huile(produits_huile)
        ventes_huile = self.seed_ventes_huile(produits_huile, vendeurs)
        releves_huile = self.seed_releves_huile(produits_huile, ventes_huile, today)

        proprietaires = self.seed_proprietaires()
        categories_vehicule = self.seed_categories_vehicule()
        vehicules = self.seed_vehicules(proprietaires, categories_vehicule)
        tarifs = self.seed_tarifs_lavage(categories_vehicule)
        lavages = self.seed_lavages(vehicules, tarifs, now)

        sales = self.seed_sales(customers, vendeurs)
        sale_items = self.seed_sale_items(sales, products)
        payments = self.seed_payments(sales)
        real_invoices = self.seed_real_invoices(sales)
        credit_notes = self.seed_credit_notes(sales)

        cashflows = self.seed_cashflows(bank_accounts, today)
        reconciliations = self.seed_reconciliations(bank_accounts, bank_transactions, today)
        forecasts = self.seed_forecasts(bank_accounts, today)

        return {
            "tier_discounts": len(tier_discounts),
            "coupons": len(coupons),
            "customers": len(customers),
            "newsletters": len(newsletters),
            "loyalty_cards": len(loyalty_cards),
            "accounts": len(accounts),
            "journals": len(journals),
            "tax_rates": len(tax_rates),
            "bank_accounts": len(bank_accounts),
            "entries": len(entries),
            "bank_transactions": len(bank_transactions),
            "tax_declarations": len(tax_declarations),
            "vendeurs": len(vendeurs),
            "caisse_sessions": len(caisse_sessions),
            "ventes_vendeur": len(ventes_vendeur),
            "entrepots": len(entrepots),
            "categories": len(categories),
            "rayons": len(rayons),
            "products": len(products),
            "lots": len(lots),
            "stocks": len(stocks),
            "mouvements_stock": len(mouvements),
            "suppliers": len(suppliers),
            "purchase_orders": len(purchase_orders),
            "purchase_order_lines": len(order_lines),
            "receptions": len(receptions),
            "supplier_invoices": len(supplier_invoices),
            "reorder_rules": len(reorder_rules),
            "supplier_payments": len(supplier_payments),
            "barcodes": len(barcodes),
            "labels": len(labels),
            "citernes": len(citernes),
            "pompes": len(pompes),
            "approvisionnements": len(approvisionnements),
            "ventes_carburant": len(ventes_carburant),
            "releves": len(releves),
            "formats_gaz": len(formats_gaz),
            "approvisionnements_gaz": len(approvisionnements_gaz),
            "ventes_gaz": len(ventes_gaz),
            "releves_gaz": len(releves_gaz),
            "produits_huile": len(produits_huile),
            "approvisionnements_huile": len(approvisionnements_huile),
            "ventes_huile": len(ventes_huile),
            "releves_huile": len(releves_huile),
            "proprietaires": len(proprietaires),
            "categories_vehicule": len(categories_vehicule),
            "vehicules": len(vehicules),
            "tarifs": len(tarifs),
            "lavages": len(lavages),
            "sales": len(sales),
            "sale_items": len(sale_items),
            "payments": len(payments),
            "real_invoices": len(real_invoices),
            "credit_notes": len(credit_notes),
            "cashflows": len(cashflows),
            "reconciliations": len(reconciliations),
            "forecasts": len(forecasts),
        }

    def seed_tier_discounts(self):
        data = [("STANDARD", "0.00"), ("ARGENT", "3.00"), ("OR", "5.00"), ("PLATINE", "7.50")]
        rows = []
        for tier, discount in data:
            obj, _ = TierDiscount.objects.get_or_create(
                tier=tier,
                defaults={"discount_percent": Decimal(discount)},
            )
            rows.append(obj)
        return rows

    def seed_coupons(self, today):
        data = [("DEMO10", "10.00"), ("DEMO15", "15.00")]
        rows = []
        for code, discount in data:
            obj, _ = Coupon.objects.get_or_create(
                code=code,
                defaults={
                    "discount_percent": Decimal(discount),
                    "valid_from": today,
                    "valid_to": today + timezone.timedelta(days=90),
                    "active": True,
                },
            )
            rows.append(obj)
        return rows

    def seed_customers(self):
        data = [
            ("Client Demo 1", "demo.client1@soluvente.local", "+221770000001", "STANDARD", 120),
            ("Client Demo 2", "demo.client2@soluvente.local", "+221770000002", "ARGENT", 320),
            ("Client Demo 3", "demo.client3@soluvente.local", "+221770000003", "OR", 560),
        ]
        rows = []
        for name, email, phone, tier, points in data:
            obj, _ = Customer.objects.get_or_create(
                email=email,
                defaults={
                    "name": name,
                    "phone": phone,
                    "tier": tier,
                    "points": points,
                    "notes": "Client d'exemple",
                },
            )
            rows.append(obj)
        return rows

    def seed_newsletters(self, customers):
        newsletter, _ = Newsletter.objects.get_or_create(
            name="Newsletter Demo",
            defaults={
                "description": "Newsletter d'exemple pour la démonstration",
                "segment_tier": "ARGENT",
                "subject": "Promotions de la semaine",
                "content": "Contenu de démonstration pour tester les newsletters.",
            },
        )
        newsletter.recipients.set(customers)
        return [newsletter]

    def seed_loyalty_cards(self, customers):
        rows = []
        for customer in customers:
            card_number = f"CARD{customer.id:06d}"
            obj, _ = LoyaltyCard.objects.get_or_create(
                customer=customer,
                defaults={
                    "card_number": card_number,
                    "qr_code": f"https://soluvente.local/loyalty/{card_number}",
                },
            )
            rows.append(obj)
        return rows

    def seed_accounts(self):
        data = [
            ("101", "Caisse", "ACTIF"),
            ("521", "Banque principale", "ACTIF"),
            ("701", "Ventes marchandises", "PRODUIT"),
            ("601", "Achats marchandises", "CHARGE"),
            ("512", "Banque", "ACTIF"),
            ("531", "Caisse quotidienne", "ACTIF"),
            ("411", "Clients", "ACTIF"),
            ("606", "Achats non stockes", "CHARGE"),
        ]
        rows = []
        for code, name, account_type in data:
            obj, _ = Account.objects.get_or_create(code=code, defaults={"name": name, "type": account_type})
            rows.append(obj)
        return rows

    def seed_journals(self):
        data = [("Ventes", "VTE"), ("Banque", "BNQ"), ("Achats", "ACH")]
        rows = []
        for name, code in data:
            obj, _ = Journal.objects.get_or_create(code=code, defaults={"name": name})
            rows.append(obj)
        return rows

    def seed_tax_rates(self):
        data = [("TVA standard", "18.00"), ("TVA réduite", "10.00")]
        rows = []
        for name, rate in data:
            obj, _ = TaxRate.objects.get_or_create(name=name, defaults={"rate": Decimal(rate)})
            rows.append(obj)
        return rows

    def seed_bank_accounts(self):
        data = [
            ("Compte exploitation", "CBAO", "SN00DEMO0000000001"),
            ("Compte mobile", "Ecobank", "SN00DEMO0000000002"),
        ]
        rows = []
        for name, bank_name, iban in data:
            obj, _ = BankAccount.objects.get_or_create(
                name=name,
                bank_name=bank_name,
                defaults={"iban": iban},
            )
            rows.append(obj)
        return rows

    def seed_entries(self, accounts, journals, today):
        mapping = {account.code: account for account in accounts}
        journal_map = {journal.code: journal for journal in journals}
        data = [
            (journal_map["VTE"], mapping["101"], "DEMO-ECR-001", "Encaissement comptoir", "15000.00", "0.00"),
            (journal_map["VTE"], mapping["701"], "DEMO-ECR-002", "Produit des ventes", "0.00", "15000.00"),
        ]
        rows = []
        for journal, account, reference, label, debit, credit in data:
            obj, _ = Entry.objects.get_or_create(
                reference=reference,
                account=account,
                defaults={
                    "journal": journal,
                    "date": today,
                    "label": label,
                    "debit": Decimal(debit),
                    "credit": Decimal(credit),
                },
            )
            rows.append(obj)
        return rows

    def seed_bank_transactions(self, bank_accounts, today):
        data = [
            (bank_accounts[0], today, "Versement demo", "45000.00", True),
            (bank_accounts[0], today, "Paiement fournisseur demo", "-12000.00", False),
            (bank_accounts[1], today, "Recharge mobile money", "18000.00", True),
        ]
        rows = []
        for bank_account, date, description, amount, reconciled in data:
            obj, _ = BankTransaction.objects.get_or_create(
                bank_account=bank_account,
                date=date,
                description=description,
                defaults={"amount": Decimal(amount), "reconciled": reconciled},
            )
            rows.append(obj)
        return rows

    def seed_tax_declarations(self, today):
        obj, _ = TaxDeclaration.objects.get_or_create(
            period_start=today.replace(day=1),
            period_end=today,
            defaults={"total_sales": Decimal("185000.00"), "total_tax": Decimal("33300.00")},
        )
        return [obj]

    def seed_vendeurs(self):
        data = [
            ("Aminata", "Fall", "aminata.demo@soluvente.local", "+221771111111", "demo-vendeuse-1", "4.50"),
            ("Moussa", "Ndiaye", "moussa.demo@soluvente.local", "+221772222222", "demo-vendeur-2", "5.00"),
        ]
        rows = []
        for firstname, lastname, email, phone, username, commission in data:
            user, _ = User.objects.get_or_create(
                username=username,
                defaults={"first_name": firstname, "last_name": lastname, "email": email},
            )
            obj, created = Vendeur.objects.get_or_create(
                email=email,
                defaults={
                    "firstname": firstname,
                    "lastname": lastname,
                    "phone": phone,
                    "username": username,
                    "date_embauche": timezone.localdate(),
                    "commission_percent": Decimal(commission),
                    "user": user,
                    "password_hash": "",
                },
            )
            if created or not obj.password_hash:
                obj.user = user
                obj.phone = obj.phone or phone
                obj.set_password("Demo-1234")
                obj.save(update_fields=["user", "phone", "password_hash"])
            rows.append(obj)
        return rows

    def seed_caisse_sessions(self, vendeurs):
        rows = []
        for index, vendeur in enumerate(vendeurs, start=1):
            obj, _ = CaisseSession.objects.get_or_create(
                vendeur=vendeur,
                notes_ouverture=f"Session demo {index}",
                defaults={
                    "montant_ouverture": Decimal("25000.00") + Decimal(index * 5000),
                    "statut": "ouverte",
                },
            )
            rows.append(obj)
        return rows

    def seed_ventes_vendeur(self, vendeurs, sessions):
        rows = []
        data = [
            (vendeurs[0], sessions[0], "12500.00", 6, "especes"),
            (vendeurs[1], sessions[1], "18750.00", 9, "carte"),
        ]
        for vendeur, session, montant, articles, moyen in data:
            obj, _ = VentesVendeur.objects.get_or_create(
                vendeur=vendeur,
                montant=Decimal(montant),
                nombre_articles=articles,
                moyen_paiement=moyen,
                defaults={"caisse_session": session},
            )
            rows.append(obj)
        return rows

    def seed_entrepots(self):
        data = [("Entrepot Central", "Zone industrielle Dakar"), ("Reserve Boutique", "Plateau Dakar")]
        rows = []
        for name, adresse in data:
            obj, _ = Entrepot.objects.get_or_create(name=name, defaults={"adresse": adresse})
            rows.append(obj)
        return rows

    def seed_categories(self):
        names = ["Epicerie", "Boissons", "Hygiene"]
        rows = []
        for name in names:
            obj, _ = Category.objects.get_or_create(name=name)
            rows.append(obj)
        return rows

    def seed_rayons(self, entrepots):
        data = [
            ("Allee A", entrepots[0]),
            ("Allee B", entrepots[0]),
            ("Reserve", entrepots[1]),
        ]
        rows = []
        for name, entrepot in data:
            obj, _ = Rayon.objects.get_or_create(name=name, entrepot=entrepot)
            rows.append(obj)
        return rows

    def seed_products(self, categories):
        data = [
            ("Riz parfume 1kg", categories[0], "750.00", "2000000000001", 10),
            ("Eau minerale 1.5L", categories[1], "590.00", "2000000000002", 12),
            ("Savon doux 200g", categories[2], "650.00", "2000000000003", 8),
            ("Biscuits chocolat", categories[0], "800.00", "2000000000008", 6),
        ]
        rows = []
        for name, category, price, barcode, stock_minimum in data:
            obj, _ = Product.objects.get_or_create(
                name=name,
                defaults={
                    "category": category,
                    "price": Decimal(price),
                    "barcode": barcode,
                    "stock_minimum": stock_minimum,
                },
            )
            rows.append(obj)
        return rows

    def seed_lots(self, products, today):
        rows = []
        for index, product in enumerate(products, start=1):
            obj, _ = Lot.objects.get_or_create(
                product=product,
                numero=f"LOT-DEMO-{index:03d}",
                defaults={"quantite": 50 + index * 10, "date_expiration": today + timezone.timedelta(days=180)},
            )
            rows.append(obj)
        return rows

    def seed_stocks(self, products, entrepots, rayons):
        rows = []
        for index, product in enumerate(products):
            obj, _ = Stock.objects.get_or_create(
                product=product,
                entrepot=entrepots[0],
                rayon=rayons[index % len(rayons)],
                defaults={"quantite": 40 + (index * 5)},
            )
            rows.append(obj)
        return rows

    def seed_mouvements_stock(self, products, entrepots, lots):
        rows = []
        for index, product in enumerate(products):
            obj, _ = MouvementStock.objects.get_or_create(
                product=product,
                type="RECEPTION",
                commentaire=f"Mouvement demo {index + 1}",
                defaults={
                    "quantité": 10 + index,
                    "destination_entrepot": entrepots[0],
                    "lot": lots[index],
                },
            )
            rows.append(obj)
        return rows

    def seed_suppliers(self):
        data = [
            ("Fournisseur Demo 1", "fournisseur1@soluvente.local", "+221773333333"),
            ("Fournisseur Demo 2", "fournisseur2@soluvente.local", "+221774444444"),
        ]
        rows = []
        for name, email, phone in data:
            obj, _ = Supplier.objects.get_or_create(
                name=name,
                defaults={"email": email, "phone": phone, "address": "Dakar", "payment_terms": "30 jours"},
            )
            rows.append(obj)
        return rows

    def seed_purchase_orders(self, suppliers):
        rows = []
        for index, supplier in enumerate(suppliers, start=1):
            obj, _ = PurchaseOrder.objects.get_or_create(
                supplier=supplier,
                notes=f"Commande demo {index}",
                defaults={"status": "SENT"},
            )
            rows.append(obj)
        return rows

    def seed_purchase_order_lines(self, orders, products):
        rows = []
        pairs = [
            (orders[0], products[0], 25, "500.00", 20),
            (orders[0], products[1], 20, "420.00", 20),
            (orders[1], products[2], 30, "350.00", 30),
        ]
        for order, product, quantity, unit_price, received_quantity in pairs:
            obj, _ = PurchaseOrderLine.objects.get_or_create(
                order=order,
                product=product,
                defaults={
                    "quantity": quantity,
                    "unit_price": Decimal(unit_price),
                    "received_quantity": received_quantity,
                },
            )
            rows.append(obj)
        return rows

    def seed_receptions(self, orders):
        rows = []
        for index, order in enumerate(orders, start=1):
            obj, _ = Reception.objects.get_or_create(order=order, notes=f"Reception demo {index}")
            rows.append(obj)
        return rows

    def seed_supplier_invoices(self, suppliers, orders, today):
        rows = []
        data = [
            (suppliers[0], orders[0], "FACT-DEMO-001", "18500.00"),
            (suppliers[1], orders[1], "FACT-DEMO-002", "10500.00"),
        ]
        for supplier, order, number, amount_ht in data:
            obj, _ = SupplierInvoice.objects.get_or_create(
                number=number,
                defaults={
                    "supplier": supplier,
                    "amount_ht": Decimal(amount_ht),
                    "vat_rate": Decimal("18.00"),
                    "due_date": today + timezone.timedelta(days=30),
                    "order": order,
                    "status": "pending",
                },
            )
            rows.append(obj)
        return rows

    def seed_reorder_rules(self, products, suppliers):
        rows = []
        for index, product in enumerate(products[:2]):
            obj, _ = ReorderRule.objects.get_or_create(
                product=product,
                supplier=suppliers[index],
                defaults={"threshold": 15, "target": 60},
            )
            rows.append(obj)
        return rows

    def seed_supplier_payments(self, invoices):
        rows = []
        for index, invoice in enumerate(invoices, start=1):
            obj, _ = SupplierPayment.objects.get_or_create(
                supplier_invoice=invoice,
                reference=f"PAY-DEMO-{index:03d}",
                defaults={"method": "VIR", "amount": invoice.amount_ttc or invoice.amount_ht},
            )
            rows.append(obj)
        return rows

    def seed_barcodes(self, products):
        rows = []
        for product in products:
            obj, _ = BarcodeEAN13.objects.get_or_create(product=product, defaults={"ean13_code": ""})
            rows.append(obj)
        return rows

    def seed_barcode_labels(self, barcodes):
        rows = []
        for barcode in barcodes[:2]:
            obj, _ = BarcodeLabel.objects.get_or_create(
                barcode=barcode,
                label_format="A4_4",
                defaults={"quantity": 12},
            )
            rows.append(obj)
        return rows

    def seed_citernes(self):
        data = [
            ("Citerne Super", TypeCarburant.SUPER, "10000.00", "800.00"),
            ("Citerne Diesel", TypeCarburant.DIESEL, "12000.00", "900.00"),
        ]
        rows = []
        for nom, type_carburant, capacite, seuil in data:
            obj, _ = Citerne.objects.get_or_create(
                nom=nom,
                defaults={
                    "type_carburant": type_carburant,
                    "capacite_litres": Decimal(capacite),
                    "seuil_alerte_litres": Decimal(seuil),
                },
            )
            rows.append(obj)
        return rows

    def seed_pompes(self, citernes):
        rows = []
        for index, citerne in enumerate(citernes, start=1):
            obj, _ = Pompe.objects.get_or_create(nom=f"Pompe {index}", defaults={"citerne": citerne})
            rows.append(obj)
        return rows

    def seed_approvisionnements(self, citernes):
        rows = []
        data = [
            ("APP-DEMO-001", citernes[0], "3000.00", "875.00", "SAR Oil"),
            ("APP-DEMO-002", citernes[1], "4500.00", "790.00", "Petro Supply"),
        ]
        for reference, citerne, litres, prix, fournisseur in data:
            obj, _ = Approvisionnement.objects.get_or_create(
                reference=reference,
                defaults={
                    "citerne": citerne,
                    "litres_livres": Decimal(litres),
                    "prix_achat_litre": Decimal(prix),
                    "fournisseur": fournisseur,
                    "mode_reglement": ModeReglement.VIREMENT,
                },
            )
            rows.append(obj)
        return rows

    def seed_ventes_carburant(self, pompes, vendeurs):
        rows = []
        data = [
            ("VCA-DEMO-001", pompes[0], "25.500", "990.00", vendeurs[0], "DK-1234-AA"),
            ("VCA-DEMO-002", pompes[1], "40.000", "920.00", vendeurs[1], "DK-5678-BB"),
        ]
        for reference, pompe, litres, prix, vendeur, plaque in data:
            obj, _ = VenteCarburant.objects.get_or_create(
                reference=reference,
                defaults={
                    "pompe": pompe,
                    "litres_vendus": Decimal(litres),
                    "prix_unitaire": Decimal(prix),
                    "mode_paiement": ModeReglement.ESPECES,
                    "plaque_vehicule": plaque,
                    "vendeur": vendeur,
                    "client_info": "Client demo carburant",
                },
            )
            rows.append(obj)
        return rows

    def seed_releves(self, pompes, ventes, today):
        vente_map = {}
        for vente in ventes:
            vente_map.setdefault(vente.pompe_id, Decimal("0.000"))
            vente_map[vente.pompe_id] += vente.litres_vendus

        rows = []
        for pompe in pompes:
            litres = vente_map.get(pompe.id, Decimal("0.000"))
            obj, _ = ReleveJournalier.objects.get_or_create(
                pompe=pompe,
                date=today,
                defaults={
                    "index_debut": Decimal("1000.000"),
                    "index_fin": Decimal("1000.000") + litres,
                    "litres_vendus": litres,
                    "montant_total": sum((v.montant_total for v in ventes if v.pompe_id == pompe.id), Decimal("0.00")),
                    "statut": ReleveJournalier.Statut.CLOTURE,
                    "notes": "Releve demo",
                },
            )
            rows.append(obj)
        return rows

    def seed_formats_gaz(self):
        data = [
            ('Bouteille Butane 6 kg', TypeGaz.BUTANE, '6.00', 18, 6, 4, '5500.00', '18000.00'),
            ('Bouteille Propane 12 kg', TypeGaz.PROPANE, '12.00', 10, 3, 3, '12000.00', '36000.00'),
        ]
        rows = []
        for nom, type_gaz, capacite, stock_plein, stock_vide, alerte, recharge, pleine in data:
            obj, _ = FormatBouteilleGaz.objects.get_or_create(
                nom=nom,
                defaults={
                    'type_gaz': type_gaz,
                    'capacite_kg': Decimal(capacite),
                    'stock_plein': stock_plein,
                    'stock_vide': stock_vide,
                    'stock_alerte': alerte,
                    'prix_recharge': Decimal(recharge),
                    'prix_bouteille_pleine': Decimal(pleine),
                    'actif': True,
                },
            )
            rows.append(obj)
        return rows

    def seed_approvisionnements_gaz(self, formats_gaz):
        rows = []
        data = [
            ('AGZ-DEMO-001', formats_gaz[0], 6, '5200.00', 'Gaz Sénégal'),
            ('AGZ-DEMO-002', formats_gaz[1], 4, '11200.00', 'SeneGaz Distribution'),
        ]
        for reference, format_bouteille, quantite, cout, fournisseur in data:
            obj, _ = ApprovisionnementGaz.objects.get_or_create(
                reference=reference,
                defaults={
                    'format_bouteille': format_bouteille,
                    'quantite_bouteilles': quantite,
                    'cout_unitaire': Decimal(cout),
                    'fournisseur': fournisseur,
                    'mode_reglement': ModeReglementGaz.VIREMENT,
                },
            )
            rows.append(obj)
        return rows

    def seed_ventes_gaz(self, formats_gaz, vendeurs):
        rows = []
        data = [
            ('VGZ-DEMO-001', formats_gaz[0], TypeOperationGaz.RECHARGE, 2, '5500.00', vendeurs[0], 'Client demo gaz 1'),
            ('VGZ-DEMO-002', formats_gaz[1], TypeOperationGaz.VENTE_COMPLETE, 1, '36000.00', vendeurs[1], 'Client demo gaz 2'),
        ]
        for reference, format_bouteille, operation, quantite, prix, vendeur, client in data:
            obj, _ = VenteGaz.objects.get_or_create(
                reference=reference,
                defaults={
                    'format_bouteille': format_bouteille,
                    'type_operation': operation,
                    'quantite_bouteilles': quantite,
                    'prix_unitaire': Decimal(prix),
                    'mode_paiement': ModeReglementGaz.ESPECES,
                    'vendeur': vendeur,
                    'client_info': client,
                    'telephone_client': '+221770001122',
                },
            )
            rows.append(obj)
        return rows

    def seed_releves_gaz(self, formats_gaz, ventes_gaz, today):
        vente_map = {}
        montant_map = {}
        for vente in ventes_gaz:
            vente_map.setdefault(vente.format_bouteille_id, 0)
            montant_map.setdefault(vente.format_bouteille_id, Decimal('0.00'))
            vente_map[vente.format_bouteille_id] += vente.quantite_bouteilles
            montant_map[vente.format_bouteille_id] += vente.montant_total

        rows = []
        for format_bouteille in formats_gaz:
            obj, _ = ReleveJournalierGaz.objects.get_or_create(
                format_bouteille=format_bouteille,
                date=today,
                defaults={
                    'quantite_bouteilles': vente_map.get(format_bouteille.id, 0),
                    'montant_total': montant_map.get(format_bouteille.id, Decimal('0.00')),
                    'statut': ReleveJournalierGaz.Statut.CLOTURE,
                    'notes': 'Releve demo gaz',
                },
            )
            rows.append(obj)
        return rows

    def seed_produits_huile(self):
        data = [
            ('Quartz 5000', 'TotalEnergies', TypeHuile.MOTEUR, '20W50', '5.00', 18, 5, '14000.00', '18000.00'),
            ('Rimula', 'Shell', TypeHuile.MOTEUR, '15W40', '1.00', 30, 8, '3500.00', '5000.00'),
        ]
        rows = []
        for nom, marque, type_huile, viscosite, contenance, stock, alerte, achat, vente in data:
            obj, _ = ProduitHuile.objects.get_or_create(
                nom=nom,
                marque=marque,
                defaults={
                    'type_huile': type_huile,
                    'viscosite': viscosite,
                    'contenance_litres': Decimal(contenance),
                    'stock_unites': stock,
                    'stock_alerte': alerte,
                    'prix_achat_unitaire': Decimal(achat),
                    'prix_vente_unitaire': Decimal(vente),
                    'actif': True,
                },
            )
            rows.append(obj)
        return rows

    def seed_approvisionnements_huile(self, produits_huile):
        rows = []
        data = [
            ('AHL-DEMO-001', produits_huile[0], 6, '13800.00', 'Lubri Supply'),
            ('AHL-DEMO-002', produits_huile[1], 12, '3300.00', 'Oil Market'),
        ]
        for reference, produit, quantite, achat, fournisseur in data:
            obj, _ = ApprovisionnementHuile.objects.get_or_create(
                reference=reference,
                defaults={
                    'produit': produit,
                    'quantite_unites': quantite,
                    'prix_achat_unitaire': Decimal(achat),
                    'fournisseur': fournisseur,
                    'mode_reglement': ModeReglementHuile.VIREMENT,
                },
            )
            rows.append(obj)
        return rows

    def seed_ventes_huile(self, produits_huile, vendeurs):
        rows = []
        data = [
            ('VHL-DEMO-001', produits_huile[0], 2, '18000.00', vendeurs[0], 'DK-3344-CC'),
            ('VHL-DEMO-002', produits_huile[1], 4, '5000.00', vendeurs[1], 'DK-7788-DD'),
        ]
        for reference, produit, quantite, prix, vendeur, immatriculation in data:
            obj, _ = VenteHuile.objects.get_or_create(
                reference=reference,
                defaults={
                    'produit': produit,
                    'quantite_unites': quantite,
                    'prix_unitaire': Decimal(prix),
                    'mode_paiement': ModeReglementHuile.ESPECES,
                    'vendeur': vendeur,
                    'client_info': 'Client demo huile',
                    'immatriculation': immatriculation,
                },
            )
            rows.append(obj)
        return rows

    def seed_releves_huile(self, produits_huile, ventes_huile, today):
        vente_map = {}
        montant_map = {}
        for vente in ventes_huile:
            vente_map.setdefault(vente.produit_id, 0)
            montant_map.setdefault(vente.produit_id, Decimal('0.00'))
            vente_map[vente.produit_id] += vente.quantite_unites
            montant_map[vente.produit_id] += vente.montant_total

        rows = []
        for produit in produits_huile:
            quantite = vente_map.get(produit.id, 0)
            obj, _ = ReleveJournalierHuile.objects.get_or_create(
                produit=produit,
                date=today,
                defaults={
                    'quantite_unites': quantite,
                    'litres_vendus': Decimal(quantite) * produit.contenance_litres,
                    'montant_total': montant_map.get(produit.id, Decimal('0.00')),
                    'statut': ReleveJournalierHuile.Statut.CLOTURE,
                    'notes': 'Releve demo huile',
                },
            )
            rows.append(obj)
        return rows

    def seed_proprietaires(self):
        data = [
            ("Mamadou Dieng", "+221775555555", "mamadou.vehicule@soluvente.local"),
            ("Khady Ba", "+221776666666", "khady.vehicule@soluvente.local"),
        ]
        rows = []
        for nom, telephone, email in data:
            obj, _ = ProprietaireVehicule.objects.get_or_create(
                telephone=telephone,
                defaults={"nom_complet": nom, "email": email, "adresse": "Dakar"},
            )
            rows.append(obj)
        return rows

    def seed_categories_vehicule(self):
        rows = []
        for nom in ["Berline", "SUV"]:
            obj, _ = CategorieVehicule.objects.get_or_create(nom=nom, defaults={"description": f"Categorie {nom}"})
            rows.append(obj)
        return rows

    def seed_vehicules(self, proprietaires, categories):
        data = [
            (proprietaires[0], categories[0], "DK-1111-AA", "Toyota", "Corolla"),
            (proprietaires[1], categories[1], "DK-2222-BB", "Hyundai", "Santa Fe"),
        ]
        rows = []
        for proprietaire, categorie, immatriculation, marque, modele in data:
            obj, _ = Vehicule.objects.get_or_create(
                immatriculation=immatriculation,
                defaults={
                    "proprietaire": proprietaire,
                    "categorie": categorie,
                    "marque": marque,
                    "modele": modele,
                    "couleur": "Blanc",
                    "annee": 2022,
                },
            )
            rows.append(obj)
        return rows

    def seed_tarifs_lavage(self, categories):
        rows = []
        data = [
            (categories[0], TypeServiceLavage.COMPLET, "5000.00"),
            (categories[1], TypeServiceLavage.PREMIUM, "8000.00"),
        ]
        for categorie, service, prix in data:
            obj, _ = TarifLavage.objects.get_or_create(
                categorie=categorie,
                type_service=service,
                defaults={"prix": Decimal(prix), "duree_estimee_minutes": 45},
            )
            rows.append(obj)
        return rows

    def seed_lavages(self, vehicules, tarifs, now):
        rows = []
        data = [
            ("LAV-DEMO-001", vehicules[0], tarifs[0], "TERMINE"),
            ("LAV-DEMO-002", vehicules[1], tarifs[1], "EN_COURS"),
        ]
        for reference, vehicule, tarif, statut in data:
            obj, _ = LavageVehicule.objects.get_or_create(
                reference=reference,
                defaults={
                    "vehicule": vehicule,
                    "tarif": tarif,
                    "date_reception": now,
                    "date_fin": now if statut == "TERMINE" else None,
                    "statut": statut,
                    "mode_paiement": "ESP",
                    "observations": "Lavage de demonstration",
                },
            )
            rows.append(obj)
        return rows

    def seed_sales(self, customers, vendeurs):
        data = [
            (customers[0], vendeurs[0], "4450.00", "PAYEE"),
            (customers[1], vendeurs[1], "2490.00", "PAYEE"),
            (None, vendeurs[0], "1300.00", "OUVERTE"),
        ]
        rows = []
        for customer, vendeur, total, status in data:
            obj, _ = Sale.objects.get_or_create(
                customer=customer,
                vendeur=vendeur,
                total=Decimal(total),
                status=status,
            )
            rows.append(obj)
        return rows

    def seed_sale_items(self, sales, products):
        rows = []
        data = [
            (sales[0], products[0], 2, "750.00"),
            (sales[0], products[1], 1, "590.00"),
            (sales[0], products[2], 3, "650.00"),
            (sales[1], products[3], 2, "800.00"),
            (sales[1], products[1], 1, "590.00"),
            (sales[2], products[2], 2, "650.00"),
        ]
        for sale, product, quantity, price in data:
            obj, _ = SaleItem.objects.get_or_create(
                sale=sale,
                product=product,
                defaults={"quantity": quantity, "price": Decimal(price)},
            )
            rows.append(obj)
        return rows

    def seed_payments(self, sales):
        rows = []
        data = [
            (sales[0], PaymentMethod.ESPECES, "4450.00", None, None),
            (sales[1], PaymentMethod.WAVE, "2490.00", "+221778888888", "WAVE-DEMO-001"),
            (sales[2], PaymentMethod.CB, "1300.00", None, None),
        ]
        for sale, method, amount, phone, transaction_id in data:
            obj, _ = Payment.objects.get_or_create(
                sale=sale,
                method=method,
                defaults={"amount": Decimal(amount), "phone_number": phone, "transaction_id": transaction_id},
            )
            rows.append(obj)
        return rows

    def seed_real_invoices(self, sales):
        rows = []
        for sale in sales[:2]:
            obj, _ = RealInvoice.objects.get_or_create(sale=sale)
            rows.append(obj)
        return rows

    def seed_credit_notes(self, sales):
        obj, _ = CreditNote.objects.get_or_create(sale=sales[1], amount=Decimal("300.00"))
        return [obj]

    def seed_cashflows(self, bank_accounts, today):
        data = [
            ("ENCAISSEMENT", "25000.00", "Encaissement boutique", bank_accounts[0]),
            ("DECAISSEMENT", "-9000.00", "Paiement frais livraison", bank_accounts[0]),
        ]
        rows = []
        for flow_type, amount, description, bank_account in data:
            obj, _ = CashFlow.objects.get_or_create(
                date=today,
                description=description,
                bank_account=bank_account,
                defaults={"type": flow_type, "amount": Decimal(amount)},
            )
            rows.append(obj)
        return rows

    def seed_reconciliations(self, bank_accounts, bank_transactions, today):
        rows = []
        obj, _ = BankReconciliation.objects.get_or_create(
            bank_account=bank_accounts[0],
            statement_date=today,
            defaults={
                "statement_balance": Decimal("33000.00"),
                "system_balance": Decimal("0.00"),
                "notes": "Rapprochement demo",
                "is_reconciled": True,
            },
        )
        obj.reconciled_transactions.set(bank_transactions[:2])
        rows.append(obj)
        return rows

    def seed_forecasts(self, bank_accounts, today):
        rows = []
        for index, bank_account in enumerate(bank_accounts, start=1):
            obj, _ = TreasuryForecast.objects.get_or_create(
                bank_account=bank_account,
                period_year=today.year,
                period_month=today.month + index - 1 if today.month + index - 1 <= 12 else today.month,
                defaults={
                    "projected_inflows": Decimal("85000.00"),
                    "projected_outflows": Decimal("42000.00"),
                    "projected_balance": Decimal("0.00"),
                    "confidence": "MOYENNE",
                    "notes": "Projection demo",
                },
            )
            rows.append(obj)
        return rows