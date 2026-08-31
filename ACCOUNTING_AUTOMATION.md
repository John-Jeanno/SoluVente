# 📊 Automatisation Comptable - SoluVente Sénégal

## Vue d'ensemble

Le module **Comptabilité** centralise automatiquement toutes les opérations comptables (ventes, achats, paiements) sans saisie manuelle. Les écritures comptables (OHADA) sont créées **en temps réel** via les signaux Django.

## 🎯 Fonctionnalités principales

### 1️⃣ Ventes Client → Écritures automatiques
Quand une **vente** est enregistrée, 2 écritures sont automatiquement créées :
- **Débit Clients (411)** | **Crédit Ventes (707)** → Montant HT
- **Débit Clients (411)** | **Crédit TVA collectée (445)** → TVA 18%

**Exemple** : Vente 100 000 FCFA HT
```
Débit 411 Clients : 100 000 FCFA
Crédit 707 Ventes : 100 000 FCFA

Débit 411 Clients : 18 000 FCFA (TVA)
Crédit 445 TVA collectée : 18 000 FCFA
```

### 2️⃣ Paiements Client → Écritures de trésorerie
Quand un **paiement** est reçu, 2 écritures sont créées :
- **Débit Banque/Caisse** | **Crédit Clients (411)**

Comptes de réception selon le mode :
- **Espèces** → Caisse (531)
- **Carte bancaire, Chèque, Mobile Money** → Banque (512)

**Exemple** : Paiement 118 000 FCFA par Carte bancaire
```
Débit 512 Banque : 118 000 FCFA
Crédit 411 Clients : 118 000 FCFA
```

### 3️⃣ Factures Fournisseur → Écritures d'achat
Quand une **facture fournisseur** est créée, 2 écritures sont créées :
- **Débit Achats (606)** | **Crédit Fournisseurs (401)** → Montant HT
- **Débit TVA déductible (441)** | **Crédit Fournisseurs (401)** → TVA

**Exemple** : Achat 250 000 FCFA HT
```
Débit 606 Achats : 250 000 FCFA
Crédit 401 Fournisseurs : 250 000 FCFA

Débit 441 TVA déductible : 45 000 FCFA
Crédit 401 Fournisseurs : 45 000 FCFA
```

### 4️⃣ Paiements Fournisseur → Écritures de dépenses
Quand un **paiement fournisseur** est effectué, 2 écritures sont créées :
- **Débit Fournisseurs (401)** | **Crédit Banque/Caisse**

**Exemple** : Paiement 295 000 FCFA par Virement
```
Débit 401 Fournisseurs : 295 000 FCFA
Crédit 512 Banque : 295 000 FCFA
```

## 🔧 Architecture technique

### Fichiers clés
- `comptabilite/accounting_automation.py` → Logique d'automatisation
- `comptabilite/signals.py` → Signaux Django
- `comptabilite/apps.py` → Enregistrement des signaux
- `achats/models.py` → Modèle `SupplierPayment` ajouté
- `achats/admin.py` → Enregistrement `SupplierPayment` dans l'admin

### Signaux enregistrés
```python
@receiver(post_save, sender='ventes.Sale')
# Crée automatiquement les écritures lors de la création d'une vente

@receiver(post_save, sender='ventes.Payment')
# Crée automatiquement les écritures lors de la réception d'un paiement

@receiver(post_save, sender='achats.SupplierInvoice')
# Crée automatiquement les écritures lors de la création d'une facture fournisseur

@receiver(post_save, sender='achats.SupplierPayment')
# Crée automatiquement les écritures lors du paiement d'une facture fournisseur
```

## 📋 Comptes OHADA utilisés (Sénégal)

| Code | Intitulé | Type | Usage |
|------|----------|------|-------|
| **411** | Clients | Actif | Ventes, Paiements clients |
| **401** | Fournisseurs | Actif | Achats, Paiements fournisseurs |
| **512** | Banque | Actif | Paiements bancaires |
| **531** | Caisse | Actif | Paiements espèces |
| **707** | Ventes de marchandises | Produits | Revenus de ventes |
| **606** | Achats de marchandises | Charges | Coûts d'achat |
| **445** | TVA collectée | Passif | TVA client (18%) |
| **441** | TVA déductible | Actif | TVA fournisseur (18%) |

## 🚀 Utilisation

### Via l'admin Django
1. **Créer une vente** → `/admin/ventes/invoice/add/`
   - Les écritures sont créées automatiquement

2. **Enregistrer un paiement client** → `/admin/ventes/payment/add/`
   - Les écritures de trésorerie sont créées automatiquement

3. **Créer une facture fournisseur** → `/admin/achats/supplierinvoice/add/`
   - Les écritures d'achat sont créées automatiquement

4. **Enregistrer un paiement fournisseur** → `/admin/achats/supplierpayment/add/`
   - Les écritures de dépense sont créées automatiquement

### Via code Python
```python
from ventes.models import Sale
from decimal import Decimal

# Créer une vente (écritures créées automatiquement)
sale = Sale.objects.create(
    total=Decimal('100000.00'),
    status='OUVERTE'
)
# ✓ 2 écritures créées automatiquement
```

### Visualiser les écritures
1. Aller à `/admin/comptabilite/entry/`
2. Filtrer par référence (ex: `VTE-000001`) ou par compte
3. Consulter le **Solde** par compte en `/admin/comptabilite/account/`

## 📊 Rapports comptables

Pour consulter les écritures par compte :
```
Admin → Comptabilité → Comptes
↓
Voir le solde de chaque compte (débits - crédits)
```

## ⚙️ Configuration Sénégal

- **Devise** : FCFA (XOF)
- **TVA standard** : 18%
- **Plan comptable** : OHADA (Ouest Africain)
- **Fuseau horaire** : Dakar (UTC+0)
- **Langues** : Français

Paramètres dans `/SoluVente/settings.py` :
```python
CURRENCY_CODE = 'XOF'
CURRENCY_SYMBOL = 'FCFA'
LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Africa/Dakar'
```

## 🧪 Test de l'automatisation

Exécuter le script de test :
```bash
python3 test_accounting_automation.py
```

Résultats :
- ✓ Vente créée → Écritures vérifiées
- ✓ Paiement client → Écritures de trésorerie vérifiées
- ✓ Facture fournisseur → Écritures d'achat vérifiées
- ✓ Paiement fournisseur → Écritures de dépense vérifiées

## 🔍 Troubleshooting

### Les écritures n'sont pas créées
1. Vérifier que `comptabilite` est dans `INSTALLED_APPS`
2. S'assurer que les signaux sont activés dans `comptabilite/apps.py`
3. Vérifier les logs pour les erreurs

### Les comptes n'existent pas
Les comptes OHADA doivent être créés via le seed :
```bash
python3 manage.py seed_comptabilite
```

### TVA incorrecte
Vérifier le taux TVA dans `settings.py` :
```python
SENEGAL_CONFIG = {
    'VAT_RATES': {
        'STANDARD': 18,  # Sénégal: 18%
    }
}
```

## 📝 Notes importantes

- ✅ **Automatique** : Aucune saisie manuelle requise
- ✅ **Temps réel** : Écritures créées immédiatement
- ✅ **OHADA conforme** : Respecte les normes sénégalaises
- ✅ **Auditables** : Références traçables (VTE-, ACH-, PY-, etc.)
- ✅ **Réversibles** : Les écritures sont modifiables via l'admin

## 🎓 Formation rapide

Le système fonctionne ainsi :
```
Opération commerciale (Vente, Paiement, Achat)
          ↓
   Signal Django déclenché
          ↓
   Automatisation comptable
          ↓
   Écritures créées dans la BD
          ↓
   Soldes mis à jour par compte
```

**Résultat** : Un système comptable complet, sans saisie manuelle !

---

**Version** : 1.0  
**Date** : 23 mars 2026  
**Localisé pour** : Sénégal (OHADA)
