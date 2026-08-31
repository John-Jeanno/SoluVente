from django.core.management.base import BaseCommand
from decimal import Decimal
from comptabilite.models import Account, Journal, Entry, BankAccount, BankTransaction


class Command(BaseCommand):
    help = 'Crée des données de démonstration pour le module comptabilité'

    def handle(self, *args, **options):
        self.stdout.write('> Création des comptes...')

        # Comptes du grand livre - Plan comptable OHADA adapté au Sénégal
        comptes_data = [
            # Actif immobilisé
            ('201', 'Frais d\'établissement', 'Actif'),
            ('203', 'Frais de développement', 'Actif'),
            ('205', 'Concessions et droits similaires', 'Actif'),
            ('206', 'Brevets, licences, logiciels', 'Actif'),
            ('207', 'Fonds commercial', 'Actif'),
            ('208', 'Autres immobilisations incorporelles', 'Actif'),
            
            # Actif circulant
            ('301', 'Matières premières', 'Actif'),
            ('302', 'Marchandises', 'Actif'),
            ('303', 'Produits en cours', 'Actif'),
            ('304', 'Produits intermédiaires', 'Actif'),
            ('305', 'Produits finis', 'Actif'),
            ('306', 'Prestations de services', 'Actif'),
            ('307', 'Stocks en cours de route', 'Actif'),
            
            # Trésorerie
            ('401', 'Fournisseurs', 'Actif'),
            ('402', 'Fournisseurs - Effets à payer', 'Actif'),
            ('403', 'Fournisseurs - Retenues de garantie', 'Actif'),
            ('404', 'Fournisseurs d\'immobilisations', 'Actif'),
            ('405', 'Fournisseurs - Titres de paiement', 'Actif'),
            ('408', 'Fournisseurs - Factures non parvenues', 'Actif'),
            ('409', 'Fournisseurs débiteurs', 'Actif'),
            
            ('411', 'Clients', 'Actif'),
            ('412', 'Clients - Effets à recevoir', 'Actif'),
            ('413', 'Clients - Retenues de garantie', 'Actif'),
            ('414', 'Clients d\'immobilisations', 'Actif'),
            ('415', 'Clients - Titres de paiement', 'Actif'),
            ('416', 'Clients douteux ou litigieux', 'Actif'),
            ('417', 'Créances sur cessions d\'immobilisations', 'Actif'),
            ('418', 'Clients - Factures à établir', 'Actif'),
            ('419', 'Clients créditeurs', 'Actif'),
            
            ('431', 'Capital souscrit - non appelé', 'Actif'),
            ('432', 'Actionnaires - Capital souscrit appelé', 'Actif'),
            ('433', 'Actionnaires - Versements reçus', 'Actif'),
            ('434', 'Actionnaires - Versements exigibles', 'Actif'),
            ('435', 'Banques centrales', 'Actif'),
            ('436', 'État et autres collectivités publiques', 'Actif'),
            ('437', 'Autres organismes internationaux', 'Actif'),
            ('438', 'Organismes internationaux', 'Actif'),
            ('439', 'Débiteurs divers', 'Actif'),
            
            ('441', 'TVA déductible', 'Actif'),
            ('442', 'TVA sur immobilisations', 'Actif'),
            ('443', 'TVA transférée par d\'autres entités', 'Actif'),
            ('444', 'TVA due intracommunautaire', 'Actif'),
            ('445', 'TVA collectée', 'Actif'),
            ('446', 'Taxes sur le chiffre d\'affaires déductibles', 'Actif'),
            ('447', 'Taxes sur le chiffre d\'affaires collectées', 'Actif'),
            ('448', 'Taxes sur le chiffre d\'affaires à régulariser', 'Actif'),
            
            ('451', 'Titres de placement', 'Actif'),
            ('452', 'Actions propres', 'Actif'),
            ('453', 'Actions', 'Actif'),
            ('454', 'Autres titres conférant un droit de propriété', 'Actif'),
            ('455', 'Obligations', 'Actif'),
            ('456', 'Obligations convertibles', 'Actif'),
            ('457', 'Autres titres conférant un droit de créance', 'Actif'),
            ('458', 'Titres prêtés', 'Actif'),
            ('459', 'Versements restant à effectuer sur titres non libérés', 'Actif'),
            
            ('461', 'Prêts', 'Actif'),
            ('462', 'Prêts aux associés', 'Actif'),
            ('463', 'Autres prêts', 'Actif'),
            ('464', 'Prêts au personnel', 'Actif'),
            ('465', 'Créances sur sociétés liées', 'Actif'),
            ('466', 'Créances sur dirigeants', 'Actif'),
            ('467', 'Créances sur actionnaires', 'Actif'),
            ('468', 'Billets de fonds', 'Actif'),
            ('469', 'Créances pour souscriptions en numéraire', 'Actif'),
            
            ('471', 'Charges constatées d\'avance', 'Actif'),
            ('472', 'Charges à répartir sur plusieurs exercices', 'Actif'),
            ('473', 'Charges différées', 'Actif'),
            
            ('476', 'Différences de conversion - Actif', 'Actif'),
            ('477', 'Instruments de couverture', 'Actif'),
            ('478', 'Autres charges à répartir', 'Actif'),
            ('479', 'Quotas d\'émission à recevoir', 'Actif'),
            
            # Trésorerie
            ('501', 'Valeurs à l\'encaissement', 'Actif'),
            ('502', 'Banques comptes courants', 'Actif'),
            ('503', 'Banques comptes chèques postaux', 'Actif'),
            ('504', 'Caisses', 'Actif'),
            ('505', 'Régies d\'avances et accréditifs', 'Actif'),
            ('506', 'Banques comptes d\'épargne', 'Actif'),
            ('507', 'Banques comptes d\'épargne à régime spécial', 'Actif'),
            ('508', 'Intérêts courus', 'Actif'),
            ('509', 'Concours bancaires courants', 'Actif'),
            ('511', 'Chèques et valeurs à encaisser', 'Actif'),
            ('512', 'Banques', 'Actif'),
            ('513', 'Caisses régionales de crédit agricole mutuel', 'Actif'),
            ('514', 'Sociétés financières', 'Actif'),
            ('515', 'Banques établissements financiers et assimilés', 'Actif'),
            ('516', 'Établissements financiers', 'Actif'),
            ('517', 'Autres organismes financiers', 'Actif'),
            ('518', 'Intérêts courus sur titres', 'Actif'),
            ('519', 'Concours bancaires spéciaux', 'Actif'),
            
            # Comptes de charges
            ('601', 'Achats de marchandises', 'Charges'),
            ('602', 'Achats de matières premières et fournitures', 'Charges'),
            ('603', 'Variations des stocks de biens achetés', 'Charges'),
            ('604', 'Achats d\'études et prestations de services', 'Charges'),
            ('605', 'Achats de matériel, équipements et travaux', 'Charges'),
            ('606', 'Achats non stockés de matière et fournitures', 'Charges'),
            ('607', 'Achats de marchandises stockées', 'Charges'),
            ('608', 'Frais accessoires s\'y rapportant', 'Charges'),
            ('609', 'Rabais, remises et ristournes obtenus', 'Charges'),
            
            ('611', 'Sous-traitance générale', 'Charges'),
            ('612', 'Redevances de crédit-bail', 'Charges'),
            ('613', 'Locations immobilières', 'Charges'),
            ('614', 'Locations mobilières', 'Charges'),
            ('615', 'Entretien et réparations', 'Charges'),
            ('616', 'Primes d\'assurance', 'Charges'),
            ('617', 'Études et recherches', 'Charges'),
            ('618', 'Divers', 'Charges'),
            ('619', 'Rabais, remises et ristournes obtenus', 'Charges'),
            
            ('621', 'Personnel extérieur à l\'entité', 'Charges'),
            ('622', 'Rémunérations d\'intermédiaires et honoraires', 'Charges'),
            ('623', 'Publicité, publications, relations publiques', 'Charges'),
            ('624', 'Transports de biens et transports collectifs du personnel', 'Charges'),
            ('625', 'Déplacements, missions et réceptions', 'Charges'),
            ('626', 'Frais postaux et de télécommunications', 'Charges'),
            ('627', 'Services bancaires et assimilés', 'Charges'),
            ('628', 'Divers', 'Charges'),
            ('629', 'Rabais, remises et ristournes obtenus', 'Charges'),
            
            ('631', 'Impôts, taxes et versements assimilés', 'Charges'),
            ('632', 'Impôts sur les bénéfices', 'Charges'),
            ('633', 'Impôts sur les sociétés', 'Charges'),
            ('634', 'Impôts sur le revenu', 'Charges'),
            ('635', 'Autres impôts', 'Charges'),
            ('636', 'Droits d\'enregistrement et de timbre', 'Charges'),
            ('637', 'Pénalités, amendes fiscales et pénales', 'Charges'),
            ('638', 'Autres charges fiscales', 'Charges'),
            ('639', 'Charges fiscales sur exercices antérieurs', 'Charges'),
            
            ('641', 'Rémunérations du personnel', 'Charges'),
            ('642', 'Rémunérations du personnel extérieur', 'Charges'),
            ('643', 'Rémunérations des dirigeants', 'Charges'),
            ('644', 'Charges sociales', 'Charges'),
            ('645', 'Charges sociales sur rémunérations du personnel', 'Charges'),
            ('646', 'Charges sociales sur rémunérations des dirigeants', 'Charges'),
            ('647', 'Autres charges sociales', 'Charges'),
            ('648', 'Charges sociales diverses', 'Charges'),
            ('649', 'Charges sociales sur exercices antérieurs', 'Charges'),
            
            ('651', 'Pertes sur créances clients et autres débiteurs', 'Charges'),
            ('652', 'Quote-part de résultat sur opérations faites en commun', 'Charges'),
            ('653', 'Pertes sur créances liées', 'Charges'),
            ('654', 'Pertes sur fusions - scissions', 'Charges'),
            ('655', 'Pertes sur participations', 'Charges'),
            ('656', 'Pertes sur autres immobilisations financières', 'Charges'),
            ('657', 'Pertes sur stocks', 'Charges'),
            ('658', 'Pertes sur commandes en cours', 'Charges'),
            ('659', 'Pertes diverses', 'Charges'),
            
            ('661', 'Charges d\'intérêts', 'Charges'),
            ('662', 'Pertes sur titres de placement', 'Charges'),
            ('663', 'Pertes de change', 'Charges'),
            ('664', 'Pertes nettes sur cessions de titres', 'Charges'),
            ('665', 'Escomptes accordés', 'Charges'),
            ('666', 'Pertes sur opérations financières', 'Charges'),
            ('667', 'Charges nettes sur cessions d\'éléments d\'actif', 'Charges'),
            ('668', 'Autres charges financières', 'Charges'),
            ('669', 'Charges financières diverses', 'Charges'),
            
            ('671', 'Charges exceptionnelles sur opérations de gestion', 'Charges'),
            ('672', 'Charges exceptionnelles sur opérations en capital', 'Charges'),
            ('673', 'Charges exceptionnelles sur opérations de trésorerie', 'Charges'),
            ('674', 'Pertes exceptionnelles', 'Charges'),
            ('675', 'Charges exceptionnelles diverses', 'Charges'),
            ('676', 'Impôts exceptionnels', 'Charges'),
            ('677', 'Charges sur exercices antérieurs', 'Charges'),
            ('678', 'Autres charges exceptionnelles', 'Charges'),
            ('679', 'Charges exceptionnelles sur exercices antérieurs', 'Charges'),
            
            # Comptes de produits
            ('701', 'Ventes de produits finis', 'Produits'),
            ('702', 'Ventes de produits intermédiaires', 'Produits'),
            ('703', 'Ventes de produits résiduels', 'Produits'),
            ('704', 'Travaux', 'Produits'),
            ('705', 'Études', 'Produits'),
            ('706', 'Prestations de services', 'Produits'),
            ('707', 'Ventes de marchandises', 'Produits'),
            ('708', 'Produits des activités annexes', 'Produits'),
            ('709', 'Rabais, remises et ristournes accordés', 'Produits'),
            
            ('711', 'Variation des stocks de produits en cours', 'Produits'),
            ('712', 'Variation des stocks de produits finis', 'Produits'),
            ('713', 'Variation des stocks de produits intermédiaires', 'Produits'),
            ('714', 'Variation des stocks de produits résiduels', 'Produits'),
            ('715', 'Dépréciations des stocks', 'Produits'),
            ('716', 'Dépréciations des en-cours de production', 'Produits'),
            ('717', 'Dépréciations des en-cours de services', 'Produits'),
            ('718', 'Produits nets sur cessions d\'éléments d\'actif', 'Produits'),
            ('719', 'Autres produits de gestion courante', 'Produits'),
            
            ('721', 'Immobilisations incorporelles', 'Produits'),
            ('722', 'Immobilisations corporelles', 'Produits'),
            ('723', 'Immobilisations financières', 'Produits'),
            ('724', 'Produits des cessions d\'éléments d\'actif', 'Produits'),
            ('725', 'Quote-part de résultat sur opérations faites en commun', 'Produits'),
            ('726', 'Subventions d\'équilibre', 'Produits'),
            ('727', 'Subventions d\'investissement', 'Produits'),
            ('728', 'Autres produits d\'exploitation', 'Produits'),
            ('729', 'Produits d\'exploitation divers', 'Produits'),
            
            ('731', 'Produits financiers de participations', 'Produits'),
            ('732', 'Produits des autres immobilisations financières', 'Produits'),
            ('733', 'Revenus des autres créances financières', 'Produits'),
            ('734', 'Revenus des titres de placement', 'Produits'),
            ('735', 'Escomptes obtenus', 'Produits'),
            ('736', 'Gains de change', 'Produits'),
            ('737', 'Produits nets sur cessions de titres', 'Produits'),
            ('738', 'Autres produits financiers', 'Produits'),
            ('739', 'Produits financiers divers', 'Produits'),
            
            ('741', 'Produits exceptionnels sur opérations de gestion', 'Produits'),
            ('742', 'Produits exceptionnels sur opérations en capital', 'Produits'),
            ('743', 'Produits exceptionnels sur opérations de trésorerie', 'Produits'),
            ('744', 'Gains exceptionnels', 'Produits'),
            ('745', 'Produits exceptionnels divers', 'Produits'),
            ('746', 'Quote-part de subventions d\'investissement virée au résultat', 'Produits'),
            ('747', 'Produits sur exercices antérieurs', 'Produits'),
            ('748', 'Autres produits exceptionnels', 'Produits'),
            ('749', 'Produits exceptionnels sur exercices antérieurs', 'Produits'),
            
            # Comptes de capitaux propres
            ('101', 'Capital social', 'Capitaux'),
            ('102', 'Primes d\'émission', 'Capitaux'),
            ('103', 'Primes d\'apport', 'Capitaux'),
            ('104', 'Écarts de réévaluation', 'Capitaux'),
            ('105', 'Écarts d\'équivalence', 'Capitaux'),
            ('106', 'Réserves', 'Capitaux'),
            ('107', 'Écart d\'acquisition', 'Capitaux'),
            ('108', 'Comptes de l\'exploitant', 'Capitaux'),
            ('109', 'Actionnaires, capital souscrit non appelé', 'Capitaux'),
            
            ('111', 'Report à nouveau (solde créditeur)', 'Capitaux'),
            ('112', 'Report à nouveau (solde débiteur)', 'Capitaux'),
            ('113', 'Résultat de l\'exercice (bénéfice)', 'Capitaux'),
            ('114', 'Résultat de l\'exercice (perte)', 'Capitaux'),
            ('115', 'Dividendes', 'Capitaux'),
            ('116', 'Réserves spéciales', 'Capitaux'),
            ('117', 'Provisions réglementées', 'Capitaux'),
            ('118', 'Provisions pour risques et charges', 'Capitaux'),
            ('119', 'Provisions pour dépréciation', 'Capitaux'),
            
            # Comptes de dettes
            ('161', 'Emprunts auprès des établissements de crédit', 'Dettes'),
            ('162', 'Emprunts auprès des actionnaires', 'Dettes'),
            ('163', 'Dettes rattachées à des participations', 'Dettes'),
            ('164', 'Autres emprunts', 'Dettes'),
            ('165', 'Dépôts et cautionnements reçus', 'Dettes'),
            ('166', 'Intérêts courus', 'Dettes'),
            ('167', 'Dettes sur acquisitions de titres', 'Dettes'),
            ('168', 'Autres dettes financières', 'Dettes'),
            ('169', 'Primes de remboursement des obligations', 'Dettes'),
        ]
        
        comptes_crees = []
        for code, name, type_compte in comptes_data:
            compte, created = Account.objects.get_or_create(
                code=code,
                defaults={'name': name, 'type': type_compte}
            )
            if created:
                comptes_crees.append(compte)
        
        self.stdout.write(f'  - {len(comptes_crees)} nouveaux comptes créés')
        self.stdout.write('  - Comptes disponibles :')
        for compte in Account.objects.all().order_by('code'):
            self.stdout.write(f'    • {compte.code} - {compte.name} ({compte.type})')

        # Journal
        journal, _ = Journal.objects.get_or_create(code='SA', defaults={'name': 'Journal des ventes'})
        self.stdout.write(f'> Journal : {journal.code} - {journal.name}')

        # Exemples d'écritures comptables
        Entry.objects.get_or_create(
            journal=journal,
            date='2026-03-20',
            reference='VTE-20260320-01',
            account=Account.objects.get(code='512'),
            label='Encaissement vente client',
            defaults={'debit': Decimal('150000.00'), 'credit': Decimal('0.00')},
        )
        Entry.objects.get_or_create(
            journal=journal,
            date='2026-03-20',
            reference='VTE-20260320-01',
            account=Account.objects.get(code='707'),
            label='Chiffre d\'affaires vente facturée',
            defaults={'debit': Decimal('0.00'), 'credit': Decimal('150000.00')},
        )

        self.stdout.write('> Ecritures de démonstration insérées.')

        # Comptes bancaires sénégalais
        bank1, _ = BankAccount.objects.get_or_create(
            name='Compte courant principal',
            defaults={'bank_name': 'CBAO - Groupe Attijariwafa Bank', 'iban': 'SN1200100100012345678901234'}
        )
        bank2, _ = BankAccount.objects.get_or_create(
            name='Compte d\'épargne',
            defaults={'bank_name': 'BICIS', 'iban': 'SN1200200200012345678901234'}
        )
        bank3, _ = BankAccount.objects.get_or_create(
            name='Compte professionnel',
            defaults={'bank_name': 'Ecobank Sénégal', 'iban': 'SN1200300300012345678901234'}
        )

        self.stdout.write('> Comptes bancaires :')
        for b in [bank1, bank2, bank3]:
            self.stdout.write(f'    • {b.bank_name} - {b.name} ({b.iban})')

        # Opérations bancaires de démonstration
        BankTransaction.objects.get_or_create(
            bank_account=bank1,
            date='2026-03-20',
            description='Encaissement vente en banque',
            defaults={'amount': Decimal('150000.00'), 'reconciled': False},
        )
        BankTransaction.objects.get_or_create(
            bank_account=bank1,
            date='2026-03-21',
            description='Paiement fournisseur',
            defaults={'amount': Decimal('-80000.00'), 'reconciled': False},
        )
        BankTransaction.objects.get_or_create(
            bank_account=bank2,
            date='2026-03-22',
            description='Virement épargne',
            defaults={'amount': Decimal('50000.00'), 'reconciled': False},
        )
        BankTransaction.objects.get_or_create(
            bank_account=bank3,
            date='2026-03-23',
            description='Paiement loyer professionnel',
            defaults={'amount': Decimal('-250000.00'), 'reconciled': False},
        )

        self.stdout.write('> Transactions bancaires de démonstration insérées.')
        self.stdout.write(self.style.SUCCESS('Seed comptabilité terminé.'))
