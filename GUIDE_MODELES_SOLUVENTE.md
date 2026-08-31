# Guide d'Utilisateur - Modèles de SoluVente

## Vue d'ensemble

SoluVente est un système de gestion intégré pour supermarchés comprenant plusieurs modules interconnectés. Ce guide présente tous les modèles de données avec une explication détaillée de l'utilité de chacun dans le système.

## 1. Application ACHATS (Gestion des achats et fournisseurs)

### 1.1 Supplier (Fournisseur)
**Description** : Base de données centralisée des fournisseurs.

**Champs principaux** :
- `nom` : Nom du fournisseur (obligatoire)
- `email` : Adresse email pour les communications
- `téléphone` : Numéro de téléphone pour les urgences
- `adresse` : Adresse complète pour la livraison
- `conditions_paiement` : Conditions de paiement (ex: "30 jours fin de mois")

**Utilité et rôle dans le système** :
- **Centralisation des informations** : Regrouper toutes les données des fournisseurs en un seul endroit
- **Suivi des relations commerciales** : Conserver l'historique des commandes et paiements par fournisseur
- **Optimisation des achats** : Faciliter la comparaison des prix et conditions entre fournisseurs
- **Communication automatisée** : Permettre l'envoi d'emails automatiques pour les commandes
- **Reporting fournisseur** : Générer des rapports sur les performances des fournisseurs

### 1.2 PurchaseOrder (Bon de commande)
**Description** : Documents officiels des commandes passées aux fournisseurs.

**Champs principaux** :
- `fournisseur` : Fournisseur destinataire de la commande
- `date` : Date de création de la commande (automatique)
- `statut` : État d'avancement (Brouillon → Envoyé → Reçu)
- `notes` : Instructions spéciales ou commentaires

**Propriétés calculées** :
- `montant_total` : Somme automatique de toutes les lignes de commande

**Utilité et rôle dans le système** :
- **Processus d'approvisionnement** : Formaliser la demande d'achat auprès des fournisseurs
- **Suivi des commandes** : Connaître l'état de chaque commande (en attente, envoyée, reçue)
- **Planification des réceptions** : Préparer l'arrivée des marchandises
- **Contrôle budgétaire** : Calculer le coût total des achats
- **Historique des transactions** : Conserver la trace de toutes les commandes passées

### 1.3 PurchaseOrderLine (Ligne de commande)
**Description** : Détail précis de chaque article commandé.

**Champs principaux** :
- `commande` : Bon de commande parent
- `produit` : Produit spécifique commandé
- `quantité` : Quantité demandée
- `prix_unitaire` : Prix unitaire négocié HT
- `quantité_reçue` : Quantité effectivement reçue (par défaut 0)

**Propriétés calculées** :
- `total` : Montant total de la ligne (quantité × prix unitaire)

**Utilité et rôle dans le système** :
- **Détail des commandes** : Spécifier exactement ce qui est commandé
- **Contrôle des réceptions** : Comparer quantité commandée vs reçue
- **Calcul des coûts** : Déterminer le montant exact de chaque ligne
- **Gestion des stocks** : Préparer l'augmentation des stocks après réception
- **Analyse des prix** : Suivre l'évolution des prix d'achat par produit

### 1.4 Reception (Bon de réception)
**Description** : Validation officielle de la réception des marchandises.

**Champs principaux** :
- `commande` : Commande d'origine dont on reçoit les produits
- `date` : Date effective de la réception
- `notes` : Commentaires sur l'état des produits reçus

**Utilité et rôle dans le système** :
- **Validation des livraisons** : Confirmer que les produits commandés sont bien arrivés
- **Mise à jour des stocks** : Déclencher l'augmentation automatique des quantités en stock
- **Contrôle qualité** : Noter les problèmes de qualité ou de quantité
- **Clôture des commandes** : Marquer les commandes comme terminées
- **Traçabilité** : Conserver la preuve de réception pour les audits

### 1.5 SupplierInvoice (Facture fournisseur)
**Description** : Gestion comptable des factures reçues avec calcul automatique de TVA.

**Champs principaux** :
- `fournisseur` : Fournisseur émetteur de la facture
- `date` : Date d'émission de la facture
- `numéro` : Numéro unique de facture (auto-généré)
- `montant_ht` : Montant hors taxes
- `taux_tva` : Taux de TVA applicable (défaut 18%)
- `montant_tva` : Montant de la TVA (calculé)
- `montant_ttc` : Montant toutes taxes comprises (calculé)
- `date_échéance` : Date limite de paiement
- `commande` : Bon de commande associé (optionnel)

**Calcul automatique** : TVA et TTC calculés lors de la sauvegarde.

**Utilité et rôle dans le système** :
- **Comptabilité fournisseur** : Enregistrer toutes les dettes envers les fournisseurs
- **Calcul automatique de TVA** : Éviter les erreurs de calcul manuel
- **Suivi des échéances** : Prévenir les retards de paiement
- **Rapprochement comptable** : Lier factures et commandes pour vérification
- **Reporting financier** : Calculer les charges d'achat TTC

## 2. Application INVENTAIRE (Gestion des stocks et produits)

### 2.1 Entrepot (Entrepôt)
**Description** : Définition physique des lieux de stockage.

**Champs principaux** :
- `nom` : Nom identifiant l'entrepôt
- `adresse` : Adresse complète de l'entrepôt

**Utilité et rôle dans le système** :
- **Organisation logistique** : Structurer les différents sites de stockage
- **Gestion multi-sites** : Permettre la gestion de plusieurs entrepôts
- **Optimisation des livraisons** : Associer les clients aux entrepôts les plus proches
- **Traçabilité géographique** : Localiser précisément les stocks
- **Planification des inventaires** : Organiser les comptages par site

### 2.2 Rayon (Rayon)
**Description** : Organisation interne des produits dans les entrepôts.

**Champs principaux** :
- `nom` : Nom du rayon (ex: "Fruits & Légumes", "Produits Laitiers")
- `entrepôt` : Entrepôt contenant ce rayon

**Utilité et rôle dans le système** :
- **Navigation en magasin** : Guider les clients vers les produits
- **Organisation du personnel** : Assigner des tâches par rayon
- **Gestion des stocks** : Localiser rapidement les produits
- **Optimisation des déplacements** : Réduire les temps de préparation de commande
- **Mise à jour des prix** : Modifier les étiquettes par rayon

### 2.3 Category (Catégorie)
**Description** : Classification hiérarchique des produits.

**Champs principaux** :
- `nom` : Nom de la catégorie (ex: "Alimentaire", "Électronique")

**Utilité et rôle dans le système** :
- **Navigation catalogue** : Organiser l'affichage des produits
- **Analyses de vente** : Regrouper les statistiques par catégorie
- **Gestion des marges** : Appliquer des stratégies par type de produit
- **Recherche produits** : Filtrer par catégories
- **Reporting commercial** : Analyser les performances par secteur

### 2.4 Product (Produit)
**Description** : Catalogue complet des articles vendus.

**Champs principaux** :
- `code_barres` : Code-barres pour identification automatique
- `nom` : Nom commercial du produit
- `catégorie` : Catégorie du produit
- `prix` : Prix de vente TTC
- `stock_minimum` : Seuil d'alerte de réapprovisionnement

**Utilité et rôle dans le système** :
- **Base de données produits** : Référentiel central de tous les articles
- **Synchronisation caisse** : Alimenter automatiquement les prix
- **Gestion des stocks** : Calculer les niveaux et alertes
- **Recherche et navigation** : Permettre la recherche par nom ou code-barres
- **Statistiques de vente** : Analyser les performances individuelles

### 2.5 Lot (Lot)
**Description** : Gestion des produits par lots avec péremption.

**Champs principaux** :
- `produit` : Produit concerné
- `numéro` : Numéro d'identification du lot
- `quantité` : Quantité totale dans ce lot
- `date_expiration` : Date limite de consommation

**Utilité et rôle dans le système** :
- **Sécurité alimentaire** : Traquer les dates de péremption
- **Gestion FIFO** : Vendre les produits les plus anciens en premier
- **Rappels de lot** : Identifier rapidement les produits problématiques
- **Traçabilité** : Retracer l'origine des produits en cas de problème
- **Optimisation des stocks** : Éviter les pertes par péremption

### 2.6 Stock (Stock)
**Description** : Niveaux de stock par produit et emplacement précis.

**Champs principaux** :
- `produit` : Produit en stock
- `entrepôt` : Lieu de stockage
- `rayon` : Emplacement précis dans l'entrepôt
- `quantité` : Quantité disponible

**Contraintes** : Un seul enregistrement par combinaison produit/entrepôt/rayon.

**Utilité et rôle dans le système** :
- **Contrôle des quantités** : Connaître exactement le stock disponible
- **Alertes de réapprovisionnement** : Déclencher les commandes automatiquement
- **Prévention des ruptures** : Anticiper les besoins
- **Optimisation de l'espace** : Répartir les produits efficacement
- **Inventaires tournants** : Faciliter les comptages partiels

### 2.7 MouvementStock (Mouvement de stock)
**Description** : Historique complet de tous les mouvements de stock.

**Types de mouvement** :
- **RECEPTION** : Arrivée de marchandises commandées
- **TRANSFERT** : Déplacement entre entrepôts
- **AJUSTEMENT** : Correction manuelle (inventaire, pertes)
- **VENTE** : Diminution lors des ventes
- **CORRECTION** : Rectification d'erreurs

**Champs principaux** :
- `produit` : Produit concerné
- `quantité` : Quantité du mouvement (+ ou -)
- `type` : Nature du mouvement
- `date` : Date et heure du mouvement
- `entrepôt_source` / `entrepôt_destination` : Lieux impliqués
- `lot` : Lot concerné (optionnel)
- `commentaire` : Explication du mouvement

**Utilité et rôle dans le système** :
- **Traçabilité complète** : Connaître l'historique de chaque produit
- **Analyse des pertes** : Identifier les causes de diminution de stock
- **Optimisation des achats** : Analyser les fréquences de réapprovisionnement
- **Contrôle d'inventaire** : Vérifier la cohérence des stocks
- **Reporting logistique** : Mesurer l'efficacité de la supply chain

## 3. Application VENTES (Gestion commerciale)

### 3.1 Sale (Vente)
**Description** : Enregistrement des transactions commerciales.

**Champs principaux** :
- `client` : Client effectuant l'achat (optionnel pour ventes comptant)
- `vendeur` : Employé ayant réalisé la vente
- `date` : Date et heure précises de la transaction
- `total` : Montant total TTC de la vente
- `statut` : État de la vente (ouverte, complétée, annulée)

**Utilité et rôle dans le système** :
- **Suivi des transactions** : Enregistrer chaque vente avec précision
- **Analyse des performances** : Mesurer le chiffre d'affaires par période
- **Gestion des vendeurs** : Attribuer les ventes aux employés
- **Historique client** : Conserver l'historique d'achat par client
- **Reporting commercial** : Analyser les tendances de vente

### 3.2 SaleItem (Article de vente)
**Description** : Détail de chaque produit vendu dans une transaction.

**Champs principaux** :
- `vente` : Vente parente
- `produit` : Produit vendu
- `quantité` : Quantité vendue
- `prix` : Prix unitaire au moment de la vente

**Propriétés calculées** :
- `total_price` : Montant total de l'article (quantité × prix)

**Utilité et rôle dans le système** :
- **Détail des paniers** : Connaître exactement ce qui a été acheté
- **Mise à jour des stocks** : Diminuer automatiquement les quantités
- **Analyse des prix** : Suivre l'évolution des prix de vente
- **Marges par produit** : Calculer la rentabilité individuelle
- **Préférences clients** : Analyser les produits les plus populaires

### 3.3 Payment (Paiement)
**Description** : Gestion des règlements des ventes.

**Méthodes de paiement supportées** :
- **ESPÈCES** : Paiement en liquide
- **CARTE BANCAIRE** : CB, Visa, Mastercard
- **CHÈQUE** : Paiement par chèque
- **ORANGE MONEY/WAVE** : Solutions de mobile money

**Champs principaux** :
- `sale` : Vente concernée
- `method` : Mode de paiement utilisé
- `amount` : Montant payé
- `phone_number` : Numéro pour mobile money
- `transaction_id` : Référence de transaction Wave

**Utilité et rôle dans le système** :
- **Validation des paiements** : Confirmer que les ventes sont payées
- **Suivi des encaissements** : Alimenter la trésorerie
- **Analyse des méthodes** : Préférences des clients
- **Réconciliation bancaire** : Lier paiements et relevés bancaires
- **Sécurité** : Traquer les transactions suspectes

### 3.4 Invoice (Facture)
**Description** : Documents officiels pour les ventes clients.

**Champs principaux** :
- `vente` : Vente associée (relation unique)
- `date` : Date d'émission de la facture
- `numéro` : Numéro de facture unique et séquentiel

**Utilité et rôle dans le système** :
- **Documents légaux** : Fournir des factures conformes
- **Suivi comptable** : Enregistrer les créances clients
- **Relation client** : Fournir des justificatifs d'achat
- **Rappels de paiement** : Base pour les relances
- **Archivage** : Conserver les preuves de vente

### 3.5 CreditNote (Avoir)
**Description** : Gestion des remboursements et avoirs clients.

**Champs principaux** :
- `vente` : Vente d'origine à rembourser
- `date` : Date de création de l'avoir
- `numéro` : Numéro unique d'avoir
- `montant` : Montant de l'avoir

**Utilité et rôle dans le système** :
- **Service client** : Traiter les retours et insatisfactions
- **Contrôle des remboursements** : Éviter les abus
- **Ajustement comptable** : Corriger les écritures de vente
- **Fidélisation** : Transformer les problèmes en opportunités
- **Analyse des retours** : Identifier les produits problématiques

## 4. Application CLIENTS (Gestion de la relation client)

### 4.1 Customer (Client)
**Description** : Base de données clients avec programme de fidélité intégré.

**Niveaux de fidélité** :
- **STANDARD** : Client de base
- **ARGENT** : Niveau intermédiaire
- **OR** : Niveau avancé
- **PLATINE** : Niveau premium

**Champs principaux** :
- `nom` : Nom complet du client
- `email` : Adresse email pour communications
- `téléphone` : Numéro de téléphone
- `niveau` : Niveau dans le programme de fidélité
- `points` : Points de fidélité accumulés
- `notes` : Informations complémentaires

**Utilité et rôle dans le système** :
- **Base clients** : Centraliser toutes les informations clients
- **Programme fidélité** : Gérer automatiquement les points et niveaux
- **Marketing ciblé** : Segmenter la clientèle par profil
- **Historique d'achat** : Connaître les habitudes de consommation
- **Service personnalisé** : Adapter l'offre aux préférences

### 4.2 Coupon (Coupon)
**Description** : Système de coupons de réduction temporaires.

**Champs principaux** :
- `code` : Code unique à saisir
- `pourcentage_remise` : Pourcentage de remise
- `valide_depuis` : Date de début de validité
- `valide_jusquà` : Date d'expiration
- `actif` : Statut d'activation

**Utilité et rôle dans le système** :
- **Promotion commerciale** : Attirer et fidéliser les clients
- **Contrôle des remises** : Limiter les abus et gérer les budgets
- **Marketing saisonnier** : Campagnes promotionnelles ciblées
- **Analyse d'efficacité** : Mesurer le ROI des promotions
- **Personnalisation** : Offres spécifiques par client

### 4.3 LoyaltyCard (Carte de fidélité)
**Description** : Support physique des cartes de fidélité clients.

**Champs principaux** :
- `client` : Client propriétaire (relation exclusive)
- `numéro_carte` : Numéro unique de la carte
- `code_qr` : Code QR pour identification rapide
- `créé_le` : Date d'émission de la carte

**Utilité et rôle dans le système** :
- **Identification client** : Reconnaître instantanément le client
- **Cumul automatique** : Créditer les points lors des achats
- **Sécurité** : Éviter l'usurpation d'identité
- **Suivi physique** : Gérer les cartes perdues ou volées
- **Intégration mobile** : Préparation pour applications mobiles

## 5. Application VENDEURS (Gestion des ressources humaines)

### 5.1 Vendeur (Vendeur)
**Description** : Gestion complète du personnel de vente.

**Statuts possibles** :
- **ACTIF** : Vendeur en poste
- **INACTIF** : Arrêt temporaire
- **SUSPENDU** : Suspension disciplinaire

**Champs principaux** :
- `prénom` / `nom` : Identité complète
- `email` : Contact professionnel (unique)
- `téléphone` : Numéro de téléphone
- `nom_utilisateur` : Identifiant pour le point de vente (unique)
- `hachage_mot_de_passe` : Mot de passe sécurisé
- `date_embauche` : Date d'entrée dans l'entreprise
- `statut` : État professionnel actuel
- `pourcentage_commission` : Pourcentage de commission sur ventes
- `utilisateur` : Lien optionnel vers compte Django admin

**Utilité et rôle dans le système** :
- **Contrôle d'accès** : Gestion sécurisée des connexions POS
- **Suivi des performances** : Mesurer les ventes par employé
- **Calcul des commissions** : Rémunération variable automatique
- **Gestion administrative** : Suivre les embauches et départs
- **Sécurité** : Contrôler qui peut accéder aux fonctions de vente

## 6. Application CODES (Gestion des codes-barres)

### 6.1 BarcodeEAN13 (Code EAN-13)
**Description** : Gestion automatisée des codes-barres EAN-13.

**Champs principaux** :
- `product` : Produit associé (relation obligatoire)
- `ean13_code` : Code EAN-13 unique (13 chiffres)
- `generated_at` : Date de création (automatique)

**Génération automatique** : Code EAN-13 valide créé automatiquement si non fourni.

**Utilité et rôle dans le système** :
- **Identification produit** : Reconnaissance automatique en caisse
- **Synchronisation** : Lier produits physiques et base de données
- **Vitesse de caisse** : Accélérer les passages en caisse
- **Fiabilité** : Éviter les erreurs de saisie manuelle
- **Traçabilité** : Suivre les produits individuellement

### 6.2 BarcodeLabel (Étiquette code-barres)
**Description** : Gestion de l'impression des étiquettes.

**Formats supportés** :
- **A4_4** : 4 étiquettes par feuille A4
- **A4_6** : 6 étiquettes par feuille A4
- **A4_8** : 8 étiquettes par feuille A4
- **ROLL** : Format continu 100×50mm

**Champs principaux** :
- `barcode` : Code-barres à imprimer
- `quantity` : Nombre d'étiquettes désiré
- `label_format` : Format d'impression choisi
- `printed_at` : Date d'impression effective
- `created_at` : Date de demande d'impression

**Utilité et rôle dans le système** :
- **Étiquetage produits** : Préparer les prix et codes-barres
- **Gestion des stocks** : Imprimer selon les besoins
- **Économie** : Imprimer uniquement le nécessaire
- **Traçabilité** : Suivre les impressions d'étiquettes
- **Flexibilité** : Différents formats selon l'usage

## 7. Application COMPTABILITE (Comptabilité générale)

### 7.1 Account (Compte)
**Description** : Plan comptable de l'entreprise.

**Champs principaux** :
- `code` : Numéro de compte (ex: 512000)
- `name` : Intitulé du compte
- `type` : Nature du compte (actif, passif, charges, produits)

**Utilité et rôle dans le système** :
- **Structure comptable** : Organiser les écritures par comptes
- **Conformité légale** : Respecter le plan comptable national
- **Analyse financière** : Regrouper les opérations similaires
- **Reporting** : Générer bilans et comptes de résultat
- **Contrôle** : Vérifier la cohérence des écritures

### 7.2 Journal (Journal)
**Description** : Regroupement logique des écritures comptables.

**Champs principaux** :
- `name` : Nom complet du journal
- `code` : Code abrégé du journal

**Utilité et rôle dans le système** :
- **Organisation temporelle** : Grouper par période ou type d'opération
- **Spécialisation** : Journaux dédiés (ventes, achats, banque, etc.)
- **Contrôle** : Faciliter les vérifications par domaine
- **Audit** : Simplifier les contrôles comptables
- **Historique** : Conserver la chronologie des opérations

### 7.3 Entry (Écriture)
**Description** : Enregistrements individuels des opérations comptables.

**Champs principaux** :
- `journal` : Journal d'appartenance
- `date` : Date de l'opération
- `reference` : Numéro de pièce justificative
- `account` : Compte concerné
- `label` : Description de l'opération
- `debit` : Montant au débit
- `credit` : Montant au crédit

**Utilité et rôle dans le système** :
- **Traçabilité financière** : Enregistrer chaque opération
- **Équilibre comptable** : Débit = Crédit pour chaque écriture
- **Justification** : Lier aux pièces comptables
- **Analyse** : Comprendre l'impact de chaque transaction
- **Audit** : Fournir des preuves vérifiables

### 7.4 BankAccount (Compte bancaire)
**Description** : Gestion des comptes bancaires de l'entreprise.

**Champs principaux** :
- `name` : Nom du compte (ex: "Compte principal")
- `bank_name` : Nom de l'établissement bancaire
- `iban` : Code IBAN international

**Utilité et rôle dans le système** :
- **Suivi bancaire** : Centraliser les informations bancaires
- **Rapprochement** : Lier opérations système et relevés bancaires
- **Sécurité** : Stocker les coordonnées bancaires
- **Multi-comptes** : Gérer plusieurs comptes bancaires
- **Reporting** : Analyser les flux par compte

### 7.5 BankTransaction (Opération bancaire)
**Description** : Détail des mouvements sur les comptes bancaires.

**Champs principaux** :
- `bank_account` : Compte bancaire concerné
- `date` : Date de l'opération
- `description` : Libellé de l'opération
- `amount` : Montant positif (reçu) ou négatif (payé)
- `reconciled` : Statut de rapprochement avec les relevés

**Utilité et rôle dans le système** :
- **Suivi des flux** : Connaître les entrées et sorties d'argent
- **Rapprochement bancaire** : Vérifier la cohérence des comptes
- **Trésorerie** : Prévoir les besoins en liquidités
- **Contrôle** : Détecter les anomalies bancaires
- **Justification** : Lier aux pièces comptables

### 7.6 TaxRate (Taux de TVA)
**Description** : Gestion des différents taux de TVA applicables.

**Champs principaux** :
- `name` : Nom du taux (ex: "TVA 18% standard")
- `rate` : Taux en pourcentage (ex: 18.00)

**Utilité et rôle dans le système** :
- **Conformité fiscale** : Appliquer les bons taux légaux
- **Calcul automatique** : TVA calculée sur les ventes et achats
- **Évolution** : Adapter aux changements de législation
- **Reporting** : Détailler la TVA par taux
- **Contrôle** : Vérifier l'application correcte des taux

### 7.7 TaxDeclaration (Déclaration de TVA)
**Description** : Préparation des déclarations fiscales périodiques.

**Champs principaux** :
- `period_start` / `period_end` : Période concernée
- `total_sales` : Chiffre d'affaires total
- `total_tax` : Montant de TVA due

**Utilité et rôle dans le système** :
- **Conformité fiscale** : Préparer les déclarations officielles
- **Calcul automatique** : Agréger les données de TVA
- **Contrôle** : Vérifier les montants avant déclaration
- **Historique** : Conserver les déclarations passées
- **Reporting** : Analyser l'évolution de la TVA

## 8. Application TRESORERIE (Gestion financière)

### 8.1 CashFlow (Mouvement de trésorerie)
**Description** : Suivi détaillé des entrées et sorties d'argent.

**Types de mouvement** :
- **ENCAISSEMENT** : Argent entrant (ventes, remboursements)
- **DECAISSEMENT** : Argent sortant (achats, salaires, charges)

**Champs principaux** :
- `type` : Nature du mouvement
- `amount` : Montant en FCFA
- `date` : Date effective du mouvement
- `description` : Détail de l'opération
- `bank_account` : Compte bancaire impacté
- `reference` : Numéro de pièce justificative

**Utilité et rôle dans le système** :
- **Prévision trésorerie** : Anticiper les besoins en liquidités
- **Contrôle budgétaire** : Suivre les dépenses vs budget
- **Analyse cash-flow** : Comprendre les flux financiers
- **Décisions financières** : Base pour les investissements
- **Alertes** : Détecter les problèmes de trésorerie

### 8.2 BankReconciliation (Rapprochement bancaire)
**Description** : Vérification de la concordance entre système et relevés bancaires.

**Champs principaux** :
- `bank_account` : Compte bancaire à rapprocher
- `statement_date` : Date du relevé bancaire
- `statement_balance` : Solde indiqué par la banque
- `system_balance` : Solde calculé par le système
- `difference` : Écart à justifier
- `reconciled_transactions` : Opérations rapprochées
- `is_reconciled` : Statut du rapprochement
- `notes` : Explications des écarts

**Utilité et rôle dans le système** :
- **Contrôle interne** : Vérifier l'exactitude des comptes
- **Détection d'erreurs** : Identifier les anomalies bancaires
- **Conformité** : Justifier les soldes pour les audits
- **Fiabilité** : S'assurer de la cohérence des données
- **Résolution problèmes** : Expliquer et corriger les écarts

## 9. Applications API et EXPORTS

### 9.1 API et WebAPI
**Description** : Exposition des données via interfaces programmables.

**Rôle dans le système** :
- **Intégration externe** : Connecter avec d'autres systèmes
- **Applications mobiles** : Alimenter les apps clientes
- **E-commerce** : Synchroniser avec sites web
- **Partenaires** : Partager des données contrôlées
- **Automatisation** : Déclencher des actions externes

### 9.2 Exports
**Description** : Extraction des données pour analyse externe.

**Rôle dans le système** :
- **Business Intelligence** : Alimenter les outils d'analyse
- **Reporting avancé** : Créer des rapports personnalisés
- **Archivage** : Sauvegarder les données historiquement
- **Migration** : Transférer vers d'autres systèmes
- **Conformité** : Fournir des exports réglementaires

## Relations inter-modèles et flux de données

### Chaîne logistique complète :
**Fournisseur → Commande → Réception → Stock → Vente → Paiement → Comptabilité**

### Flux financier :
**Vente → Paiement → Trésorerie → Rapprochement → Écritures comptables**

### Gestion des risques :
**Stock minimum → Alerte → Commande → Réception → Stock reconstitué**

### Relation client :
**Client → Ventes → Points fidélité → Niveau → Avantages personnalisés**

Ce guide explique l'utilité de chaque modèle dans le fonctionnement global de SoluVente, un système intégré de gestion commerciale complète pour supermarchés.
- `date` : Date de génération (automatique)
- `number` : Numéro de facture unique

**Utilisation** : Générer des factures pour les ventes clients.

### 3.5 CreditNote (Avoir)
**Description** : Gestion des avoirs et remboursements.

**Champs principaux** :
- `sale` : Vente d'origine (relation obligatoire)
- `date` : Date de création (automatique)
- `number` : Numéro d'avoir unique
- `amount` : Montant de l'avoir

**Utilisation** : Gérer les remboursements et avoirs clients.

## 4. Application CLIENTS (Gestion de la clientèle)

### 4.1 Customer (Client)
**Description** : Base de données clients avec programme de fidélité.

**Niveaux de fidélité** :
- STANDARD : Client standard
- ARGENT : Niveau Argent
- OR : Niveau Or
- PLATINE : Niveau Platine

**Champs principaux** :
- `name` : Nom du client
- `email` : Adresse email
- `phone` : Numéro de téléphone
- `tier` : Niveau de fidélité
- `points` : Points de fidélité accumulés
- `notes` : Notes sur le client

**Utilisation** : Gérer la base clients et le programme de fidélité.

### 4.2 Coupon (Coupon)
**Description** : Gestion des coupons de réduction.

**Champs principaux** :
- `code` : Code unique du coupon
- `discount_percent` : Pourcentage de remise
- `valid_from` : Date de début de validité
- `valid_to` : Date de fin de validité
- `active` : Statut d'activation

**Utilisation** : Créer et gérer les coupons de réduction.

### 4.3 LoyaltyCard (Carte de fidélité)
**Description** : Cartes de fidélité physiques des clients.

**Champs principaux** :
- `customer` : Client propriétaire (relation one-to-one)
- `card_number` : Numéro unique de la carte
- `qr_code` : Code QR de la carte
- `created_at` : Date de création (automatique)

**Utilisation** : Gérer les cartes de fidélité physiques.

## 5. Application VENDEURS (Gestion du personnel)

### 5.1 Vendeur (Vendeur)
**Description** : Gestion des vendeurs et leur accès au système.

**Statuts** :
- actif : Vendeur actif
- inactif : Vendeur inactif
- suspendu : Vendeur suspendu

**Champs principaux** :
- `firstname` : Prénom
- `lastname` : Nom
- `email` : Adresse email (unique)
- `phone` : Numéro de téléphone
- `username` : Identifiant pour le POS (unique)
- `password_hash` : Mot de passe hashé
- `date_embauche` : Date d'embauche
- `statut` : Statut du vendeur
- `commission_percent` : Pourcentage de commission
- `user` : Lien vers utilisateur Django (optionnel)

**Utilisation** : Gérer les vendeurs, leurs accès et leurs commissions.

## 6. Application CODES (Gestion des codes-barres)

### 6.1 BarcodeEAN13 (Code EAN-13)
**Description** : Gestion des codes-barres EAN-13 pour les produits.

**Champs principaux** :
- `product` : Produit associé (relation obligatoire)
- `ean13_code` : Code EAN-13 unique (13 caractères)
- `generated_at` : Date de génération (automatique)

**Génération automatique** : Si aucun code n'est fourni, un code EAN-13 valide et unique est généré automatiquement.

**Utilisation** : Associer des codes-barres aux produits pour l'inventaire et les ventes.

### 6.2 BarcodeLabel (Étiquette code-barres)
**Description** : Gestion des étiquettes d'impression pour codes-barres.

**Champs principaux** :
- `barcode` : Code-barres associé (relation obligatoire)
- `quantity` : Quantité d'étiquettes à imprimer
- `label_format` : Format d'étiquette (A4_4, A4_6, A4_8, ROLL)
- `printed_at` : Date d'impression
- `created_at` : Date de création (automatique)

**Utilisation** : Préparer les étiquettes pour impression.

## 7. Application COMPTABILITE (Comptabilité)

### 7.1 Account (Compte)
**Description** : Plan comptable de l'entreprise.

**Champs principaux** :
- `code` : Numéro de compte
- `name` : Intitulé du compte
- `type` : Type de compte

**Utilisation** : Définir le plan comptable.

### 7.2 Journal (Journal)
**Description** : Journaux comptables.

**Champs principaux** :
- `name` : Nom du journal
- `code` : Code du journal

**Utilisation** : Organiser les écritures par journaux.

### 7.3 Entry (Écriture)
**Description** : Écritures comptables individuelles.

**Champs principaux** :
- `journal` : Journal concerné (relation obligatoire)
- `date` : Date de l'écriture
- `reference` : Référence de l'opération
- `account` : Compte concerné (relation obligatoire)
- `label` : Libellé de l'écriture
- `debit` : Montant au débit
- `credit` : Montant au crédit

**Utilisation** : Enregistrer toutes les opérations comptables.

### 7.4 BankAccount (Compte bancaire)
**Description** : Comptes bancaires de l'entreprise.

**Champs principaux** :
- `name` : Nom du compte
- `bank_name` : Nom de la banque
- `iban` : IBAN du compte

**Utilisation** : Gérer les comptes bancaires pour la trésorerie.

### 7.5 BankTransaction (Opération bancaire)
**Description** : Transactions bancaires individuelles.

**Champs principaux** :
- `bank_account` : Compte bancaire (relation obligatoire)
- `date` : Date de l'opération
- `description` : Description de l'opération
- `amount` : Montant de l'opération
- `reconciled` : Statut de rapprochement

**Utilisation** : Enregistrer les opérations bancaires.

### 7.6 TaxRate (Taux de TVA)
**Description** : Taux de TVA applicables.

**Champs principaux** :
- `name` : Nom du taux
- `rate` : Taux en pourcentage

**Utilisation** : Définir les différents taux de TVA.

### 7.7 TaxDeclaration (Déclaration de TVA)
**Description** : Déclarations de TVA périodiques.

**Champs principaux** :
- `period_start` : Début de période
- `period_end` : Fin de période
- `total_sales` : Chiffre d'affaires
- `total_tax` : TVA due

**Utilisation** : Préparer les déclarations de TVA.

## 8. Application TRESORERIE (Gestion financière)

### 8.1 CashFlow (Mouvement de trésorerie)
**Description** : Suivi des encaissements et décaissements.

**Types** :
- ENCAISSEMENT : Entrées d'argent
- DECAISSEMENT : Sorties d'argent

**Champs principaux** :
- `type` : Type de mouvement
- `amount` : Montant
- `date` : Date du mouvement
- `description` : Description
- `bank_account` : Compte bancaire concerné
- `reference` : Référence de l'opération

**Utilisation** : Suivre tous les mouvements de trésorerie.

### 8.2 BankReconciliation (Rapprochement bancaire)
**Description** : Rapprochement des relevés bancaires.

**Champs principaux** :
- `bank_account` : Compte bancaire
- `statement_date` : Date du relevé
- `statement_balance` : Solde du relevé
- `system_balance` : Solde du système
- `difference` : Différence calculée
- `reconciled_transactions` : Transactions rapprochées
- `is_reconciled` : Statut de rapprochement
- `notes` : Notes complémentaires

**Utilisation** : Effectuer les rapprochements bancaires mensuels.

## 9. Applications API et EXPORTS

### 9.1 API et WebAPI
**Description** : Ces applications ne contiennent pas de modèles supplémentaires. Elles utilisent des serializers basés sur les modèles existants pour exposer l'API REST.

### 9.2 Exports
**Description** : Application d'export des données. N'ajoute pas de modèles mais fournit des fonctionnalités d'export basées sur les modèles existants.

## Relations entre les modèles

### Relations principales :
- **Achats → Inventaire** : PurchaseOrderLine → Product
- **Ventes → Clients** : Sale → Customer
- **Ventes → Vendeurs** : Sale → Vendeur
- **Ventes → Inventaire** : SaleItem → Product
- **Codes → Inventaire** : BarcodeEAN13 → Product
- **Clients → Ventes** : Customer → Sale
- **Comptabilité → Trésorerie** : BankAccount → CashFlow
- **Inventaire → Inventaire** : Stock → Product, Entrepot, Rayon

### Flux de données typique :
1. **Approvisionnement** : Supplier → PurchaseOrder → PurchaseOrderLine → Product → Stock
2. **Vente** : Customer → Sale → SaleItem → Product → Stock (diminution)
3. **Paiement** : Sale → Payment
4. **Facturation** : Sale → Invoice
5. **Comptabilité** : Toutes les transactions → Entry

Ce guide couvre tous les aspects fonctionnels de SoluVente pour une gestion complète d'un supermarché moderne.