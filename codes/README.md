# 📦 Module Codes-Barres EAN-13 - SoluVente

## Vue d'ensemble

Le module **codes** gère la génération, l'impression et le suivi des codes-barres EAN-13 pour tous les produits du supermarché SoluVente.

## Fonctionnalités

### 1. Génération de Codes-Barres EAN-13
- ✅ Génération automatique de codes EAN-13 valides
- ✅ Calcul du checksum pour garantir l'intégrité
- ✅ Génération manuelle ou par lot
- ✅ Support pour les produits existants

### 2. Gestion des Étiquettes
- ✅ Création d'étiquettes personnalisées
- ✅ 4 formats d'impression disponibles:
  - **A4_4**: 4 étiquettes par page A4 (105x74mm)
  - **A4_6**: 6 étiquettes par page A4 (105x49.5mm)
  - **A4_8**: 8 étiquettes par page A4 (105x37.125mm)
  - **ROLL**: Rouleaux continus (80x60mm)

### 3. Impression et Affichage
- ✅ Visualisation des codes-barres en temps réel
- ✅ Aperçu d'impression avant impression physique
- ✅ Suivi de l'état d'impression

## Modèles de Données

### BarcodeEAN13
```
- product (ForeignKey: Product)
- ean13_code (CharField, max 13, unique)
- generated_at (DateTimeField, auto_now_add)
```

### BarcodeLabel
```
- barcode (ForeignKey: BarcodeEAN13)
- quantity (IntegerField, default=1)
- label_format (CharField, choices: A4_4, A4_6, A4_8, ROLL)
- printed_at (DateTimeField, nullable)
- created_at (DateTimeField, auto_now_add)
```

## Commandes de Gestion

### Générer des codes-barres pour TOUS les produits sans code
```bash
python manage.py generate_barcodes --all
```

### Générer un code-barres pour un produit spécifique
```bash
python manage.py generate_barcodes --product-id 5
```

### Générer N codes-barres aléatoires
```bash
python manage.py generate_barcodes --count 20
```

## Points d'accès Web

### Page d'Accueil des Codes-Barres
```
/codes/
```
- Liste tous les codes-barres existants
- Affiche le produit associé et la date de génération
- Affiche le nombre d'étiquettes créées

### Page de Détails
```
/codes/<id>/
```
- Visualisation du code-barres en grand format
- Informations du produit associé
- Liste des étiquettes créées
- Actions: créer nouvelle étiquette, télécharger image

### Visualisation de l'Image
```
/codes/<id>/image/
```
- Retourne l'image PNG du code-barres
- Optimisée pour l'impression

### Créer une Étiquette
```
/codes/<id>/label/
```
- Formulaire pour créer une nouvelle étiquette
- Choix du nombre d'étiquettes
- Choix du format d'impression

### Aperçu d'Impression
```
/codes/label/<label_id>/print/
```
- Layout d'impression des étiquettes
- Support des formats A4 et rouleau
- Prêt pour impression physique

## Interface Admin Django

### Gestion des Codes-Barres
Accès: **Admin → Codes → Codes-Barres EAN13**

Colonnes affichées:
- Code EAN-13 (formaté)
- Produit associé
- Date de génération
- Nombre d'étiquettes créées
- Actions rapides

### Gestion des Étiquettes
Accès: **Admin → Codes → Étiquettes de Code-Barres**

Colonnes affichées:
- Code-barres et produit
- Quantité
- Format d'impression
- Statut d'impression (couleur: vert=imprimée, orange=non imprimée)
- Date de création

## Intégration avec Autres Modules

### Inventaire (inventaire.models.Product)
- Chaque produit peut avoir plusieurs codes EAN-13
- Relation via Foreign Key

### API REST (webapi)
- Accès aux codes-barres via API: `/api/products/`
- Champ `ean13_codes` disponible dans ProductSerializer

### Commerce Électronique
- Les codes EAN-13 peuvent être synchronisés avec WooCommerce
- Identifiants uniques pour l'intégration tiers

## Algorithme de Checksum EAN-13

La validation EAN-13 suit le standard:
1. Multiplier les chiffres pairs par 1 et les chiffres impairs par 3
2. Additionner tous les résultats
3. Calculer le reste modulo 10
4. Soustraire de 10 (résultat = checksum)

Exemple:
```
Code: 123456789012
Position: 1 2 3 4 5 6 7 8 9 10 11 12
Chiffre:  1 2 3 4 5 6 7 8 9 0  1  2
Poids:    1 3 1 3 1 3 1 3 1 3  1  3
-------- - - - - - - - - - -  -  -
Total: 1(1) + 2(3) + 3(1) + 4(3) + ... = 80
Checksum: (10 - (80 % 10)) % 10 = (10 - 0) % 10 = 0
EAN-13 final: 1234567890120
```

## Dépendances

### Python
- `python-barcode>=0.16.0` — Génération de codes-barres
- `Pillow>=9.0` — Traitement d'images (pour barcode)

### Django
- Django 4.2+
- Python 3.10+

## Performance et Optimisations

### Requêtes Base de Données
- Utilisation de `select_related()` pour éviter les requêtes N+1
- Index sur:
  - `BarcodeEAN13.ean13_code` (unique)
  - `BarcodeLabel.barcode_id`

### Cache des Images
- Les images de codes-barres sont générées à la demande
- Possibility d'ajouter cache HTTP (ETag, Last-Modified)

### Limitations Actuelles
- Pas de cache des images générées
- Chaque requête image génère une nouvelle image
- **TODO**: Implémenter caching avec Redis/Memcached

## Cas d'Utilisation Courants

### Imprimer les Étiquettes d'un Produit
1. Accéder à `/codes/`
2. Cliquer sur le produit désiré
3. Cliquer sur "Nouvelle Étiquette"
4. Choisir quantité et format
5. Cliquer sur "Imprimer"
6. Imprimer depuis le navigateur (Ctrl+P ou Cmd+P)

### Générer Codes-Barres en Masse
```bash
# Pour 100 produits sans code
python manage.py generate_barcodes --all

# Ou pour 50 codes aléatoires
python manage.py generate_barcodes --count 50
```

### Intégrer avec Système POS
Les codes-barres peuvent être scannés et validés lors de:
- Ristorni (scan=`/api/products/?barcode=XXXX`)
- Réception de stock (scan=`/api/stock/`)

## Sécurité et Validation

- ✅ Unicité garantie des codes EAN-13
- ✅ Validation du checksum
- ✅ Permissions admin Django appliquées
- ⚠️ TODO: Rate limiting sur génération d'images
- ⚠️ TODO: Validation du format EAN-13 côté client

## Évolutions Futures

### V1.1
- [ ] Intégration RFID (lecteurs physiques)
- [ ] Batch printing (impression groupée)
- [ ] Export CSV des codes-barres

### V1.2
- [ ] QR codes alternatifs (vs EAN-13)
- [ ] Codes-barres sérialisés par lot
- [ ] Connexion à imprimante thermique

### V1.3
- [ ] Synchronisation WooCommerce/TikTok
- [ ] Analytics des codes les plus usés
- [ ] Intégration stockage cloud (AWS S3)

## Support et Notifications

Pour utilisation avec POS:
- Scanner USB standard: compatible ✅
- Imprimante thermique: nécessite `python-escpos`
- Code acquisition: remplacé par API REST

## Documentation API

### REST Endpoints

#### GET /api/products/
Inclut le champ `ean13_codes` avec les codes EAN-13

```json
{
  "id": 1,
  "name": "Lait demi-écrémé 1L",
  "price": "1.29",
  "ean13_codes": [
    {
      "id": 1,
      "ean13_code": "3380380006211",
      "generated_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

---

**Module créé:** Phase 10 - Expansion Multi-Module
**Dernière mise à jour:** 2024
**Statut:** ✅ Production Ready
