# Constantes spécifiques au Sénégal pour SoluVente
# Ces valeurs sont basées sur la législation sénégalaise en vigueur

# Taux de TVA (Taxe sur la Valeur Ajoutée)
TVA_STANDARD = 18  # Taux normal de TVA au Sénégal
TVA_REDUIT = 0     # Taux réduit (certains produits exonérés)
TVA_ZERO = 0       # Taux zéro

# Liste des taux de TVA disponibles
TVA_RATES = [
    (TVA_ZERO, 'TVA 0%'),
    (TVA_REDUIT, 'TVA réduite 0%'),
    (TVA_STANDARD, 'TVA 18%'),
]

# Seuils fiscaux (approximatifs, à vérifier auprès des autorités)
VAT_REGISTRATION_THRESHOLD = 10000000  # Seuil d'inscription TVA (10 millions FCFA)
INCOME_TAX_THRESHOLD = 2400000         # Seuil impôt sur le revenu (2.4 millions FCFA)

# Types d'entreprises au Sénégal
COMPANY_TYPES = [
    ('EI', 'Entreprise Individuelle'),
    ('SARL', 'Société à Responsabilité Limitée'),
    ('SA', 'Société Anonyme'),
    ('SAS', 'Société par Actions Simplifiée'),
    ('SNC', 'Société en Nom Collectif'),
    ('SCS', 'Société en Commandite Simple'),
    ('GIE', 'Groupement d\'Intérêt Économique'),
]

# Régions du Sénégal
SENEGAL_REGIONS = [
    ('DK', 'Dakar'),
    ('TH', 'Thiès'),
    ('DI', 'Diourbel'),
    ('SN', 'Saint-Louis'),
    ('KA', 'Kaolack'),
    ('KO', 'Kolda'),
    ('LG', 'Louga'),
    ('MT', 'Matam'),
    ('SL', 'Sédhiou'),
    ('TC', 'Tambacounda'),
    ('ZG', 'Ziguinchor'),
    ('FK', 'Fatick'),
    ('KD', 'Kédougou'),
    ('KE', 'Kaffrine'),
]

# Banques sénégalaises principales
SENEGAL_BANKS = [
    'CBAO - Groupe Attijariwafa Bank',
    'Banque Internationale pour le Commerce et l\'Industrie du Sénégal (BICIS)',
    'Banque Sénégalo-Tunisienne pour l\'Industrie et le Commerce (BSIC)',
    'Ecobank Sénégal',
    'Société Générale de Banques au Sénégal (SGB)',
    'United Bank for Africa Sénégal (UBA)',
    'Orabank Sénégal',
    'Banque Islamique du Sénégal',
    'Banque de l\'Habitat du Sénégal (BHS)',
    'Banque de l\'Union Économique et Monétaire Ouest Africaine (BUNEC)',
    'Banque Atlantique Sénégal',
    'Banque Régionale de Solidarité (BRS)',
]

# Codes postaux principaux
MAIN_CITIES_POSTCODES = {
    'Dakar': '10000',
    'Thiès': '16000',
    'Saint-Louis': '32000',
    'Kaolack': '22000',
    'Ziguinchor': '27000',
}

# Informations de contact pour les autorités fiscales
TAX_AUTHORITY = {
    'name': 'Direction Générale des Impôts et des Domaines',
    'website': 'https://www.impots.sn',
    'phone': '+221 33 869 10 10',
    'address': 'Plateau, Dakar, Sénégal'
}

# Configuration des rapports légaux
LEGAL_REPORTS_CONFIG = {
    'vat_declaration_frequency': 'monthly',  # Déclaration TVA mensuelle
    'annual_accounts_deadline': '31/03',     # Date limite dépôt comptes annuels
    'income_tax_deadline': '31/03',          # Date limite déclaration IR
}