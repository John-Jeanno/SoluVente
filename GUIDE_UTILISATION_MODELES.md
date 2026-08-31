# 📖 Guide Complet d'Utilisation des Modèles SoluVente

**Date** : 22 mars 2026  
**Version** : 1.0  
**Système** : SoluVente - Gestion Intégrée Supermarché

---

## Table des matières

1. [ACHATS](#achats)
2. [CLIENTS](#clients)
3. [CODES](#codes)
4. [COMPTABILITÉ](#comptabilité)
5. [INVENTAIRE](#inventaire)
6. [TRÉSORERIE](#trésorerie)
7. [VENDEURS](#vendeurs)
8. [VENTES](#ventes)
9. [Flux de Travail Complets](#flux-de-travail-complets)

---

## 📥 ACHATS

### Utilité
Gérer toute la chaîne d'approvisionnement de la commande à la réception.

### Modèles et fonctionnement

| Modèle | Rôle | Utilisation |
|--------|------|-------------|
| **Fournisseurs** | Base centralisée des fournisseurs | Créer/modifier les coordonnées, conditions de paiement |
| **Bons de commande** | Commandes officielles | Créer → valider → envoyer au fournisseur |
| **Bons de réception** | Confirmation de réception | Comparer quantités reçues vs commandées |
| **Factures fournisseurs** | Gestion comptable (TVA auto) | Enregistrer pour rapprochement comptabilité |
| **Règles de réassort** | Automatisation des achats | Déclenche commandes auto quand stock < seuil |

### Flux de travail
```
Fournisseur → Bon de commande → Bon de réception → Facture → Comptabilité
```

### Comment utiliser

**Créer un fournisseur :**
1. Admin → Fournisseurs → Ajouter
2. Remplir : Nom, Email, Téléphone, Adresse, Conditions de paiement
3. Sauvegarder

**Passer une commande :**
1. Achats → Bons de commande → Nouveau
2. Sélectionner fournisseur
3. Ajouter lignes (produit, quantité, prix unitaire)
4. Montant total calculé automatiquement
5. Valider et envoyer

**Recevoir la commande :**
1. Achats → Bons de réception → Nouveau
2. Sélectionner bon de commande
3. Entrer quantité reçue vs commandé
4. Stock augmente automatiquement
5. Mouvement stock enregistré

---

## 👥 CLIENTS

### Utilité
Centraliser clients et gérer programme de fidélité automatique.

### Modèles et fonctionnement

| Modèle | Rôle | Utilisation |
|--------|------|-------------|
| **Clients** | Fiche client complète | Créer/modifier clients, stocker historique |
| **Cartes de fidélité** | Support physique | Générer numéro unique + QR code par client |
| **Niveau de fidélité** | Tiers (STANDARD/ARGENT/OR/PLATINE) | Calculé auto selon points accumulés |
| **Points fidélité** | Cumul automatique | +1 point par 1000 FCFA acheté (configurable) |
| **Coupons** | Réductions temporaires | Créer codes avec % remise et date expiration |
| **Newsletters** | Envois automatiques | Segments par niveau de fidélité |
| **Remises par niveau** | Remise progressive | Ex: OR = -5% automatique sur ventes |

### Programmation des niveaux
```
STANDARD     : 0 - 999 points = 0% remise
ARGENT       : 1 000 - 4 999 points = 2% remise
OR           : 5 000 - 9 999 points = 5% remise
PLATINE      : 10 000+ points = 10% remise
```

### Comment utiliser

**Créer un client :**
1. Clients → Ajouter client
2. Remplir : Nom, Email, Téléphone
3. Niveau = STANDARD (auto)
4. Points = 0 (auto)
5. Sauvegarder

**Émettre une carte fidélité :**
1. Sélectionner client
2. Clients → Cartes fidélité → Générer
3. Numéro unique auto-généré
4. Code QR auto-créé
5. Imprimer et remettre au client

**Appliquer remise automatique :**
1. À chaque vente, si client flashe carte
2. Système détecte niveau
3. Remise appliquée automatiquement
4. Points accumulés en temps réel

**Créer un coupon :**
1. Clients → Coupons → Ajouter
2. Code unique (ex: NOEL2024)
3. % remise (ex: 15%)
4. Date début et fin
5. Client saisit code en caisse

---

## 🏷️ CODES

### Utilité
Automatiser l'identification produit à la caisse.

### Modèles et fonctionnement

| Modèle | Rôle | Utilisation |
|--------|------|-------------|
| **Codes EAN-13** | Code unique par produit | Généré automatique si non fourni (13 chiffres valides) |
| **Étiquettes code-barres** | Impression physique | Sélectionner format (A4_4/6/8 ou ROLL) + quantité |

### Flux
```
Produit créé → EAN-13 auto-généré → Étiquette imprimée → Lecture caisse rapide
```

### Comment utiliser

**Générer un code EAN-13 :**
1. Créer produit dans Inventaire
2. Codes → Code EAN-13 → Auto-générer
3. Code unique créé automatiquement (13 chiffres valides)
4. OU fournir code fournisseur manuellement

**Imprimer étiquettes :**
1. Sélectionner code-barres
2. Codes → Étiquettes → Ajouter
3. Sélectionner format :
   - A4_4 : 4 étiquettes/feuille
   - A4_6 : 6 étiquettes/feuille
   - A4_8 : 8 étiquettes/feuille
   - ROLL : Format continu 100×50mm
4. Entrer quantité d'étiquettes
5. Imprimer
6. Coller étiquettes sur produits physiques

**Scanner à la caisse :**
1. Scanner lit code-barres
2. Produit reconnu automatiquement
3. Prix et infos chargés
4. Article ajouté au panier

---

## 💼 COMPTABILITÉ

### Utilité
Enregistrer TOUTES les opérations finanières avec conformité légale et TVA.

### Modèles et fonctionnement

| Modèle | Rôle | Utilisation |
|--------|------|-------------|
| **Plan comptable (Comptes)** | Structure (512000=caisse, 411000=clients) | Définir une fois + ne plus toucher |
| **Journaux** | Regroupement par domaine | Ventes, Achats, Banque, Trésorerie |
| **Écritures** | Chaque transaction | Auto-créées par app (ventes, achats) OU manuelles |
| **Comptes bancaires** | Info banque (IBAN) | Créer par compte |
| **Opérations bancaires** | Mouvements bancaires | Créés auto à partir paiements |
| **Taux de TVA** | % à appliquer (ex: 18%) | Créer les taux légaux |
| **Déclarations TVA** | Export fiscal | Généré auto de période à période |

### Flux
```
Vente → Écriture auto (Débit Caisse, Crédit Produit) + TVA → Rapprochement bancaire → Déclaration
```

### Comment utiliser

**Configuration initiale (une seule fois) :**
1. Comptabilité → Comptes → Créer
   - 512000 : Caisse
   - 411000 : Clients
   - 705000 : Ventes
   - 401000 : Fournisseurs
2. Comptabilité → Journaux → Créer
   - VE = Ventes
   - AC = Achats
   - BA = Banque
   - TR = Trésorerie
3. Comptabilité → Taux TVA → Créer
   - TVA 18% (défaut)
   - TVA 0% (exempt)

**Enregistrer une vente :**
1. POS → Vendre (procédure normale)
2. Système crée automatiquement :
   - Débit Caisse +100 000
   - Crédit Ventes -100 000
   - TVA 18% = 18 000 FCFA
3. Écriture au journal VE

**Enregistrer un achat :**
1. Réception confirmée
2. Facture fournisseur enregistrée
3. Système crée :
   - Débit Achats +50 000
   - Crédit Fournisseur +50 000
   - TVA 18% = 9 000 FCFA
4. Écriture au journal AC

**Faire un rapprochement bancaire :**
1. Comptabilité → Rapprochement bancaire
2. Sélectionner compte bancaire
3. Entrer solde relevé banque
4. Système calcule solde système
5. Vérifier différence
6. Valider rapprochement

**Générer déclaration TVA :**
1. Comptabilité → Déclarations TVA
2. Sélectionner période (ex: janvier 2026)
3. Générer automatiquement
4. Exporter vers trésor public

---

## 📦 INVENTAIRE

### Utilité
Connaître exactement quoi, où, combien en stock.

### Modèles et fonctionnement

| Modèle | Rôle | Utilisation |
|--------|------|-------------|
| **Produits** | Fiche complète (code-barres, catégorie, prix, stock min) | Créer/modifier article de base |
| **Catégories** | Classification (Alimentaire, Électronique, etc.) | Regrouper pour analyses |
| **Entrepôts** | Lieux physiques | Créer par bâtiment/site |
| **Rayons** | Organisation dans entrepôt | "Fruits & Légumes", "Produits laitiers" |
| **Stocks** | Quantité par lieu précis (produit + entrepôt + rayon) | Créé automatiquement à première réception |
| **Lots** | Numéro lot + date expiration | Pour produits périssables (FIFO) |
| **Mouvements stock** | Historique complet | Auto-crée à chaque: réception, vente, transfert, ajustement |

### Flux
```
Réception → Stock +X → Vente → Stock -X → Mouvement enregistré → Historique traçable
```

### Comment utiliser

**Créer une catégorie :**
1. Inventaire → Catégories → Ajouter
2. Nom (ex: "Fruits & Légumes")
3. Sauvegarder

**Créer un produit :**
1. Inventaire → Produits → Ajouter
2. Remplir :
   - Nom : "Pomme rouge"
   - Catégorie : "Fruits & Légumes"
   - Prix : 2 500 FCFA
   - Stock minimum : 50 unités
3. Système génère EAN-13 auto
4. Sauvegarder

**Gérer entrepôt et rayons :**
1. Inventaire → Entrepôts → Ajouter
   - Nom : "Entrepôt Principal"
   - Adresse : Dakar, Senegal
2. Inventaire → Rayons → Ajouter
   - Nom : "Fruits"
   - Entrepôt : "Entrepôt Principal"

**Créer lot (pour périssables) :**
1. Inventaire → Lots → Ajouter
2. Remplir :
   - Produit : "Pomme"
   - Numéro lot : "LOT001"
   - Quantité : 500 unités
   - Date expiration : 30/04/2026
3. Sauvegarder

**Consulter stock :**
1. Inventaire → Stocks
2. Voir quantité par (Produit + Entrepôt + Rayon)
3. Alerte si < stock minimum

**Voir mouvements :**
1. Inventaire → Mouvements stock
2. Filtrer par période/produit/type
3. Historique complet / traçabilité

---

## 💰 TRÉSORERIE

### Utilité
Prévoir et contrôler l'argent disponible.

### Modèles et fonctionnement

| Modèle | Rôle | Utilisation |
|--------|------|-------------|
| **Mouvements trésorerie** | Encaissement (ventes) / Décaissement (achats) | Créé auto à chaque paiement |
| **Prévisions trésorerie** | Projection besoin liquidités | Calcul auto des périodes futures |
| **Rapprochements bancaires** | Vérifier compte système vs relevé banque | Comparer soldes, clôturer période |

### Flux
```
Vente → Encaissement → Solde ↑ → Preuve bancaire → Rapprochement validé
```

### Comment utiliser

**Consulter mouvements :**
1. Trésorerie → Mouvements trésorerie
2. Voir :
   - Encaissements (ventes espèces, Wave, CB)
   - Décaissements (achats, salaires)
3. Solde par date

**Voir prévisions :**
1. Trésorerie → Prévisions trésorerie
2. Sélectionner période (ex: Mars 2026)
3. Voir besoin liquidités projeté
4. Planifier dépôts bancaires

**Faire rapprochement bancaire :**
1. Trésorerie → Rapprochements
2. Créer nouveau rapprochement
3. Entrer numéro relevé banque
4. Date relevé
5. Solde relevé
6. Système calcule solde système
7. Comparer et valider
8. Archiver document

---

## 👤 VENDEURS

### Utilité
Contrôler qui vend quoi et mesurer performances.

### Modèles et fonctionnement

| Modèle | Rôle | Utilisation |
|--------|------|-------------|
| **Vendeurs** | Fiche employé (identifiant, mot de passe, % commission) | Créer/activer pour accès POS |
| **Sessions de caisse** | Ouverture/Clôture caisse | 09h → Ouvrir caisse, 18h → Clôturer + rapport |
| **Ventes vendeurs** | Attribution vente/vendeur | Auto assignée au vendeur connecté + timestamp |

### États des Vendeurs
```
ACTIF      : Peut vendre normalement
INACTIF    : Suspendu temporairement
SUSPENDU   : Suspension disciplinaire
```

### Flux
```
Vendeur login → Session caisse ouverte → Chaque vente enregistrée sous son ID → Rapport en fin journée
```

### Comment utiliser

**Créer vendeur :**
1. Vendeurs → Vendeurs → Ajouter
2. Remplir :
   - Prénom : "Jean"
   - Nom : "Dupont"
   - Email : "jean@soluvente.sn"
   - Téléphone : "77 123 45 67"
   - Identifiant POS : "jean001"
   - Mot de passe : (sécurisé)
   - Date embauche : 15/01/2023
   - Statut : ACTIF
   - Commission : 3% (sur ventes)
3. Sauvegarder

**Ouvrir caisse :**
1. Vendeur se connecte à 09h
2. POS → Session caisse → Ouvrir
3. Entrer montant initial (ex: 100 000 FCFA)
4. Caisse ouverte pour la journée

**Vendre :**
1. (Procédure normal POS)
2. Vente auto-assignée au vendeur connecté
3. Timestamp et ID vendeur enregistrés

**Clôturer caisse :**
1. Fin journée (ex: 18h)
2. POS → Session caisse → Clôturer
3. Système génère rapport :
   - Nombre ventes : 145
   - Total ventes : 2 500 000 FCFA
   - Commission : 75 000 FCFA
   - Paiements par type
4. Comparer avec montant physique
5. Valider et clôturer

**Voir performances :**
1. Vendeurs → Rapports vendeurs
2. Sélectionner période
3. Voir total ventes / commissions / taux client fidèle
4. Comparer avec collègues

---

## 🛒 VENTES

### Utilité
Cœur du système : enregistrer chaque transaction client.

### Modèles et fonctionnement

| Modèle | Rôle | Utilisation |
|--------|------|-------------|
| **Ventes** | Transaction complète (client, vendeur, date, total, statut) | Créée chaque fois qu'on enregistre panier |
| **Articles de vente (SaleItem)** | Ligne produit (quantité, prix, montant) | Auto-ajouté pour chaque produit du panier |
| **Paiements** | Mode de paiement (Espèces, CB, Wave, Chèque) | Sélectionner type + montant après vente |
| **Factures** | Document client (numéro séquentiel auto) | Auto-généré optionnel pour traçabilité |
| **Avoirs** | Remboursement/Retour | Créer si client retourne ou insatisfait |

### Modes de paiement
```
ESPÈCES       : Liquide comptant
CARTE BANCAIRE : Visa, Mastercard, CB locale
CHÈQUE        : Chèque client
WAVE          : Mobile money (Senegal)
ORANGE MONEY  : Mobile money (Senegal)
```

### Flux complet du POS
```
Scanner produit 1 → Quantité → Ajouter panier
Scanner produit 2 → Quantité → Ajouter panier
...
"Enregistrer vente" → Vente créée + SaleItems créés
↓
Sélectionner paiement (Espèces, CB, Wave, etc.)
↓
Paiement enregistré → Stock automatiquement -1 par produit
↓
Comptabilité : Écriture auto (Caisse + Ventes + TVA)
↓
Mouvement stock : Enregistrement automatique
↓
Points fidélité : +1 par 1000 FCFA si client
↓
Ticket imprimé + Facture optionnelle
↓
Ventes Vendeurs : Mise à jour performance vendeur
```

### Comment utiliser

**Scanner produit :**
1. Caisse en session
2. Scanner code-barres (ex: pomme)
3. Produit apparaît avec prix 2 500 FCFA
4. Système demande quantité
5. Entrer 3
6. Article = 7 500 FCFA (3 × 2 500)
7. Ajouter au panier

**Ajouter plusieurs produits :**
1. Repeater étapes scanner pour chaque produit
2. Panier accumule

**Appliquer remise :**
1. Client OR → Remise 5% auto appliquée
2. OU Client fourni coupon → Entrer code
3. Remise appliquée avant paiement

**Enregistrer la vente :**
1. Clic "Enregistrer vente" ou "Finaliser"
2. Panier total : 145 000 FCFA (TTC avec TVA)
3. Vente N°12345 créée
4. Composants auto-créés :
   - 5 SaleItems
   - 1 Paiement
   - 1 Facture optionnelle
   - 1 Écriture comptable
   - 5 Mouvements stock

**Sélectionner mode paiement :**
1. "Paiement" : Sélectionner mode
   - Espèces : montant = 145 000
   - CB : Valider terminal
   - Wave : Entrer numéro + valider
2. Paiement enregistré
3. Stock -1 par produit

**Imprimer ticket :**
1. Après validation
2. Ticket de caisse imprimé automatiquement
3. Client reçoit ticket

**Générer facture :**
1. Si client demande facture
2. Clic "Imprimer facture"
3. Numéro auto-généré (ex: FAC000001)
4. Client reçoit facture + ticket

**Gérer retour/avoir :**
1. Client revient avec article défectueux
2. Ventes → Avoirs → Créer nouvel avoir
3. Sélectionner vente d'origine
4. Montant avoir = 7 500 FCFA
5. Écriture comptable inverse créée auto
6. Stock +1 au produit
7. Ticket avoir imprimé

---

## Flux de Travail Complets

### Cas 1 : Scanner produit et vendre (Fluxnormal)

```
1. Vendeur Jean se connecte 09h00
   └─ Session caisse ouverte (100 000 FCFA initial)

2. Client entre (carte fidélité OR = -5%)
   └─ Flasher carte → Historique chargé + remise active

3. Scanner 3 pommes @ 2 500 FCFA = 7 500 FCFA
   └─ Panier = 7 500

4. Scanner 2 pains @ 5 000 FCFA = 10 000 FCFA
   └─ Panier = 17 500

5. Clic "Enregistrer vente"
   └─ Vente N°12345 créée
   └─ Sous total = 17 500
   └─ Remise 5% (client OR) = -875 FCFA
   └─ Total HT = 16 625
   └─ TVA 18% = 2 992
   └─ Total TTC = 19 617 FCFA

6. Paiement Espèces : 19 617 FCFA entré
   └─ Encaissement enregistré

7. AUTO :
   └─ Stock pomme -3
   └─ Stock pain -2
   └─ Points client +19
   └─ Comptabilité : Débit Caisse, Crédit Ventes, TVA
   └─ Mouvement stock : 2 entrées

8. Ticket imprimé
   └─ Client remis ticket

9. Fin journée 18h
   └─ Clic "Clôturer caisse"
   └─ Rapport : 145 ventes, 2 500 000 FCFA, commission 75 000
   └─ Jean valide et part
```

### Cas 2 : Commande manquante & réassort automatique

```
1. Stock pommes = 48 (minimum = 50)
   └─ Alerte : Sous stock

2. Règle réassort déclenche
   └─ Créer bon commande auto
   └─ Fournisseur = "Fruits Sénégal"
   └─ Quantité = 500 pommes
   └─ Envoyer

3. Fournisseur livre 500 pommes
   └─ Bon réception créé

4. Admin reçoit et valide
   └─ Stock pommes +500 = 548
   └─ Mouvement stock creé
   └─ AUTO: Alerte levée

5. Facture fournisseur enregistrée
   └─ 500 × 4 000 FCFA = 2 000 000 FCFA
   └─ TVA 18% = 360 000
   └─ Total TTC = 2 360 000

6. Comptabilité
   └─ Débit Achats 2 000 000
   └─ Crédit Fournisseur 2 000 000
   └─ TVA 360 000
```

### Cas 3 : Fin de journée complète

```
09h00 → Jean ouvre caisse
         └─ 100 000 FCFA initial

09h00-18h00 → 145 ventes
              └─ Total 2 500 000 FCFA TTC
              └─ Commission Jean 3% = 75 000

18h00 → Jean clôt caisse
        └─ Rapport auto :
           ├─ Nombre transactions : 145
           ├─ Total encaissé : 2 500 000
           ├─ Commission : 75 000
           ├─ Espèces : 1 800 000
           ├─ CB : 500 000
           ├─ Wave : 200 000
           └─ Chèques : 0

18h15 → Dépôt compteur
        └─ Montant compté : 2 500 000 (match ✓)
        └─ Session validée

19h00 → Comptabilité auto :
        └─ Trésorerie encaisement +2 500 000
        └─ Ventes +2 500 000 HT
        └─ TVA +450 000

20h00 → Direction vérifie
        └─ Dashboard : 2 500 000 CA jour
        └─ Performance Jean : excellent
        └─ Solde caisse : 0
```

---

## 📊 Résumé Unicité d'Enregistrements

Chaque modèle a UNE SEULE responsabilité :

| Occurrence | Créé Par | Impact |
|-----------|----------|--------|
| 1 Vente | POS | Décenche 5+ traitements auto |
| 1 SaleItem | Auto (vente) | Stock -1 + Points +X |
| 1 Paiement | Auto (vente) | Trésorerie +montant |
| 1 Écriture | Auto (paiement) | Comptabilité équilibrée |
| 1 Mouvement Stock | Auto (vente) | Historique traçable |
| 1 Facture | Auto (optionnel) | Document client |
| Commission | Auto (fin jour) | Paie vendeur |
| Points Fidélité | Auto (vente) | Niveau ajusté |

---

## ✅ Checklist démarrage

- [ ] Créer 1 fournisseur test
- [ ] Créer 3 produits test
- [ ] Passer 1 commande test
- [ ] Recevoir commande
- [ ] Créer 1 client avec carte fidélité
- [ ] Faire 1ère vente test
- [ ] Clôturer caisse
- [ ] Vérifier comptabilité
- [ ] Vérifier mouvements stock
- [ ] Vérifier points client

---

**Fin du guide.**  
Pour questions, consulter : `http://localhost:8001/admin/`

