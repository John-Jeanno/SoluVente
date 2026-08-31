# Presentation du Projet SoluVente

## 1. Resume executif

SoluVente est une plateforme Django de gestion operationnelle pour commerce de detail, superette et activites de services associees. Le projet ne couvre pas seulement la vente en caisse : il relie l'inventaire, les achats, les clients, la comptabilite, la tresorerie, les vendeurs, les ressources humaines et plusieurs activites annexes comme la station carburant, le gaz, l'huile, la laverie auto et l'entretien vehicule.

Le coeur de l'application est pilote par une administration Django fortement personnalisee, completee par plusieurs tableaux de bord metier, interfaces POS et routes de reporting. Le projet est concu en francais, avec devise FCFA et fuseau Africa/Dakar, ce qui en fait une base adaptee a un contexte d'exploitation en Afrique de l'Ouest.

## 2. Objectif du projet

L'objectif de SoluVente est d'unifier dans un meme systeme :

- la gestion des stocks et produits ;
- les ventes et encaissements ;
- la relation client et la fidelite ;
- les achats fournisseurs ;
- la comptabilite et la tresorerie ;
- la gestion des vendeurs et de leurs sessions de caisse ;
- la gestion de services complementaires exploites par l'entreprise ;
- les exports, l'API et les outils d'exploitation.

Autrement dit, SoluVente se positionne comme un ERP retail et services leger, organise autour d'applications Django par domaine metier.

## 3. Vue d'ensemble de l'architecture

### Architecture applicative

- Noyau technique : package Django central SoluVente.
- Applications metier : inventaire, ventes, clients, achats, comptabilite, tresorerie, vendeurs, grh.
- Applications de services : carburant, gaz, huile, laverie, entretien.
- Applications support : codes, exports, webapi.
- Administration : Django Admin personnalise comme point d'entree principal.
- Interfaces complementaires : POS, dashboards, rapports PDF, exports, endpoints API.

### Architecture technique

- Framework principal : Django 4.2.
- API : Django REST Framework.
- Base de donnees : SQLite par defaut, configurable via variable d'environnement.
- Deploiement : Docker, Docker Compose, Gunicorn, Nginx.
- Templates : systeme de templates Django avec surcharge de l'admin et vues metier dediees.
- Middleware personnalise : securite HTTP et authentification vendeur.

### Organisation des interfaces

- Interface d'administration : pilotage central des donnees et des rapports.
- Interfaces metier dediees : ventes POS, carburant POS, gaz POS, huile POS, dashboards laverie, entretien, GRH, tresorerie, comptabilite.
- API REST : exposition de donnees pour integration ou consultation externe.

## 4. Structure generale du depot

Voici la structure logique la plus importante du projet :

```text
SoluVente/
|- SoluVente/                 # configuration Django centrale, middleware, admin, context processors
|- inventaire/               # catalogue produit, stocks, entrepots, mouvements
|- ventes/                   # ventes, paiements, factures, POS
|- clients/                  # CRM, fidelite, coupons, newsletters
|- achats/                   # fournisseurs, commandes, receptions, factures
|- comptabilite/             # comptes, journaux, ecritures, banques, taxes
|- tresorerie/               # cash-flow, rapprochements, previsions
|- vendeurs/                 # comptes vendeurs, sessions de caisse, authentification vendeur
|- grh/                      # RH, contrats, paie, presences, conges
|- carburant/                # station service
|- gaz/                      # gestion gaz
|- huile/                    # gestion huile
|- laverie/                  # lavage auto
|- entretien/                # atelier entretien vehicule
|- codes/                    # codes-barres EAN13 et etiquettes
|- exports/                  # exports Excel/CSV
|- webapi/                   # API REST active
|- api/                      # dossier present mais non branche dans l'application active
|- templates/                # templates globaux et surcharges admin
|- staticfiles/              # actifs statiques collectes
|- deploy/                   # configuration Nginx et fichiers de deploiement
|- docker-compose.yml        # orchestration conteneurs
|- Dockerfile                # image applicative
|- manage.py                 # point d'entree Django
```

## 5. Composants transverses du projet

### Package central SoluVente

Le package SoluVente joue le role de socle applicatif. Il contient notamment :

- la configuration globale Django ;
- les applications actives dans INSTALLED_APPS ;
- les middlewares personnalises ;
- le contexte global de devise FCFA ;
- les personnalisations de l'administration ;
- le tableau de bord global et le tableau de bord des modeles.

### Templates et administration personnalisee

L'administration Django est plus qu'un back-office technique. Elle sert aussi de cockpit de pilotage avec :

- navigation laterale personnalisee ;
- vues de listes specialisees ;
- indicateurs par application ;
- templates d'administration adaptes a plusieurs modules metier.

### Deploiement et exploitation

Le projet est prevu pour une execution conteneurisee :

- un conteneur web Gunicorn ;
- un conteneur Nginx pour l'exposition HTTP/HTTPS ;
- un volume pour la base SQLite ;
- un volume pour les fichiers statiques collectes.

## 6. Applications coeur de gestion

### 6.1 Inventaire

Role : piloter le catalogue produit et les stocks physiques.

Fonctionnalites principales :

- gestion des entrepots et rayons ;
- gestion des categories et produits ;
- gestion des prix de vente et d'achat ;
- gestion des lots et dates d'expiration ;
- suivi des stocks par entrepot et rayon ;
- tracabilite complete des mouvements de stock ;
- prise en charge des mouvements de sortie atelier.

Entites majeures : Entrepot, Rayon, Category, Product, Lot, Stock, MouvementStock.

Interface dominante : administration et tableaux de bord globaux.

### 6.2 Ventes

Role : enregistrer les ventes, paiements et documents commerciaux.

Fonctionnalites principales :

- interface POS ;
- gestion des ventes et lignes de vente ;
- prise en charge de plusieurs moyens de paiement ;
- generation de factures ;
- gestion des notes de credit ;
- impression de tickets ;
- integration avec vendeurs et clients.

Entites majeures : Sale, SaleItem, Payment, RealInvoice, Invoice, CreditNote.

Interface dominante : POS et administration.

### 6.3 Clients

Role : gerer la relation client et la fidelisation.

Fonctionnalites principales :

- fiches clients ;
- systeme de tiers de fidelite ;
- cartes de fidelite avec QR code ;
- coupons promotionnels ;
- remises par palier ;
- newsletters et campagnes.

Entites majeures : Customer, Coupon, LoyaltyCard, TierDiscount, Newsletter.

Interface dominante : administration, integration avec ventes.

### 6.4 Achats

Role : gerer les relations fournisseurs et les flux d'approvisionnement.

Fonctionnalites principales :

- gestion des fournisseurs ;
- bons de commande ;
- lignes de commande ;
- bons de reception ;
- factures fournisseurs ;
- paiements fournisseurs ;
- regles de reassort.

Entites majeures : Supplier, PurchaseOrder, PurchaseOrderLine, Reception, SupplierInvoice, SupplierPayment, ReorderRule.

Interface dominante : administration et impression de documents achat.

### 6.5 Comptabilite

Role : assurer le suivi comptable et la production d'etats financiers.

Fonctionnalites principales :

- plan comptable ;
- journaux comptables ;
- ecritures debit/credit ;
- comptes bancaires et transactions ;
- declaration de taxes ;
- automatisation partielle des ecritures ;
- rapports de resultats et syntheses mensuelles.

Entites majeures : Account, Journal, Entry, BankAccount, BankTransaction, TaxRate, TaxDeclaration.

Interface dominante : administration et routes de reporting comptable.

### 6.6 Tresorerie

Role : suivre les flux financiers et la liquidite de l'entreprise.

Fonctionnalites principales :

- encaissements et decaissements ;
- rapprochements bancaires ;
- previsions de tresorerie ;
- rapports par periode.

Entites majeures : CashFlow, BankReconciliation, TreasuryForecast.

Interface dominante : dashboard et rapports dedies.

### 6.7 Vendeurs

Role : gerer les utilisateurs operationnels en caisse et leurs sessions.

Fonctionnalites principales :

- authentification vendeur ;
- tableau de bord vendeur ;
- ouverture et cloture de caisse ;
- rapport de caisse ;
- historique des ventes ;
- suivi de la performance commerciale.

Entites majeures : Vendeur, CaisseSession, VentesVendeur.

Interface dominante : portail vendeur et administration.

### 6.8 GRH

Role : couvrir les besoins de gestion des ressources humaines.

Fonctionnalites principales :

- departements ;
- types de contrat ;
- employes ;
- contrats ;
- elements de paie ;
- pointage et presences ;
- types de conges et demandes de conge ;
- generation de bulletin PDF de paie.

Entites majeures : Department, ContractType, Employee, Contract, PayrollEntry, AttendanceRecord, LeaveType, LeaveRequest.

Interface dominante : administration et dashboard GRH.

## 7. Applications de services et activites annexes

### 7.1 Carburant

Role : gerer une activite de station-service.

Fonctionnalites principales :

- citernes par type de carburant ;
- pompes et index ;
- affectation des pompes aux pompistes ;
- approvisionnements ;
- ventes carburant ;
- releves journaliers ;
- rapport pompistes ;
- endpoint d'information par pompe.

Entites majeures : Citerne, Pompe, PompeAffectation, Approvisionnement, VenteCarburant, ReleveJournalier.

Interface dominante : dashboard, POS, admin.

### 7.2 Gaz

Role : gerer la vente et le rechargement de bouteilles de gaz.

Fonctionnalites principales :

- formats de bouteilles ;
- approvisionnements ;
- ventes et recharges ;
- releves journaliers ;
- consultation d'information par format.

Entites majeures : FormatBouteilleGaz, ApprovisionnementGaz, VenteGaz, ReleveJournalierGaz.

Interface dominante : dashboard, POS, admin.

### 7.3 Huile

Role : gerer les produits d'huile et leur vente.

Fonctionnalites principales :

- produits d'huile ;
- approvisionnements ;
- ventes ;
- releves journaliers ;
- endpoint de consultation par produit.

Entites majeures : ProduitHuile, ApprovisionnementHuile, VenteHuile, ReleveJournalierHuile.

Interface dominante : dashboard, POS, admin.

### 7.4 Laverie

Role : gerer l'activite de lavage auto.

Fonctionnalites principales :

- laveurs ;
- proprietaires de vehicules ;
- categories de vehicules ;
- vehicules ;
- tarification par categorie ;
- enregistrement des lavages ;
- rapport par laveur.

Entites majeures : Laveur, ProprietaireVehicule, CategorieVehicule, Vehicule, TarifLavage, LavageVehicule.

Interface dominante : dashboard, rapport, admin.

### 7.5 Entretien vehicule

Role : gerer un atelier d'entretien et de maintenance automobile.

Fonctionnalites principales :

- techniciens ;
- types d'entretien ;
- ordres d'entretien ;
- affectation des techniciens ;
- suivi des priorites et statuts ;
- pieces consommees ;
- bons de sortie atelier ;
- lien avec les fournisseurs atelier ;
- deduction du stock atelier ;
- rapport techniciens.

Entites majeures : Technicien, TypeEntretien, EntretienVehicule, AffectationEntretien, PieceConsommee, BonSortieAtelier.

Interface dominante : dashboard atelier, rapports, admin.

### 7.6 GRH comme support transversal aux operations

Bien que GRH soit une application support, elle sert aussi directement les activites de terrain via le suivi des employes, de la presence et de la paie.

## 8. Applications support et integration

### 8.1 Codes

Role : produire et imprimer des codes-barres EAN-13 et etiquettes.

Fonctionnalites principales :

- generation EAN-13 ;
- verification de checksum ;
- creation d'etiquettes multi-formats ;
- impression d'etiquettes.

Entites majeures : BarcodeEAN13, BarcodeLabel.

Interface dominante : vues dediees et administration.

### 8.2 Exports

Role : fournir des sorties Excel et CSV pour l'exploitation et le reporting.

Fonctionnalites principales :

- dashboard d'export ;
- export produits ;
- export stock ;
- export ventes.

Interface dominante : routes d'export et administration.

### 8.3 WebAPI

Role : fournir une API REST de consultation et d'integration.

Fonctionnalites principales :

- produits ;
- categories ;
- stock ;
- ventes ;
- clients ;
- cartes de fidelite ;
- fournisseurs ;
- bons de commande.

Interface dominante : endpoints REST sous le prefixe api.

### 8.4 Dossier api present mais non actif

Le depot contient un dossier api, mais l'application active exposee dans la configuration est webapi. Ce dossier doit etre considere comme technique, secondaire ou historique tant qu'il n'est pas declare dans INSTALLED_APPS et dans la configuration des URL du projet.

## 9. Parcours metier couverts par SoluVente

### 9.1 Cycle achat-stock

- creation du fournisseur ;
- emission d'un bon de commande ;
- reception des marchandises ;
- mise a jour du stock ;
- emission et suivi de facture fournisseur ;
- eventuel paiement fournisseur ;
- impact comptable et tresorerie.

### 9.2 Cycle vente-encaissement-fidelite

- ouverture de session vendeur ;
- passage en caisse via POS ;
- choix du mode de paiement ;
- emission de facture ou ticket ;
- rattachement au client si besoin ;
- alimentation de la fidelite ;
- remontée comptable et tresorerie.

### 9.3 Cycle services complementaires

Chaque service specialise suit le meme principe :

- approvisionnement ou parametrage de l'activite ;
- enregistrement de l'operation metier ;
- suivi des agents ou techniciens ;
- production de releves ou rapports ;
- pilotage via dashboard et administration.

Cela vaut pour carburant, gaz, huile, laverie et entretien vehicule.

### 9.4 Cycle RH

- creation de la structure RH ;
- gestion des employes ;
- gestion des contrats ;
- suivi de presence ;
- generation des elements de paie ;
- suivi des conges.

## 10. Interfaces principales du systeme

Les grandes familles d'acces fonctionnels sont les suivantes :

- administration centrale : point d'entree principal ;
- portail vendeur : authentification, dashboard, caisse et historique ;
- POS ventes : saisie rapide des ventes ;
- dashboards metier : carburant, gaz, huile, laverie, entretien, GRH, tresorerie ;
- rapports comptables : resultats et resumes mensuels ;
- API REST : integration externe ;
- exports : sorties Excel/CSV.

## 11. Donnees de demonstration et commandes utiles

Le projet inclut plusieurs commandes utiles pour initialiser, tester ou illustrer l'application :

- reset_admin_password : reinitialisation du compte administrateur ;
- seed_all_demo_data : jeu global de donnees de demonstration ;
- seed_demo_stats_data : jeu de donnees pour tableaux de bord ;
- seed_comptabilite : jeu de donnees comptables ;
- seed_entretien_demo : jeu de demonstration pour l'atelier entretien ;
- create_test_products : produits de test inventaire ;
- create_test_customers : clients de test ;
- init_vendeurs : initialisation des vendeurs ;
- generate_barcodes : generation de codes-barres.

## 12. Points forts du projet

- couverture large des besoins d'exploitation ;
- architecture modulaire par domaine metier ;
- forte personnalisation de l'administration Django ;
- localisation adaptee au contexte francophone et FCFA ;
- coexistence d'interfaces back-office, front-office metier et API ;
- capacite a integrer plusieurs activites dans une seule plateforme.

## 13. Points d'attention a retenir

- l'administration est la colonne vertebrale du systeme ;
- certaines applications sont tres orientees back-office, d'autres disposent de dashboards et POS dedies ;
- la base de donnees utilise SQLite par defaut, meme si l'architecture peut etre adaptee a un SGBD plus robuste ;
- le dossier api existe dans le depot mais l'API active exploitee par l'application est webapi ;
- plusieurs documents historiques et guides existent a la racine du depot pour accompagner l'evolution du projet.

## 14. Conclusion

SoluVente est un systeme de gestion modulaire centre sur le commerce de detail, mais enrichi de plusieurs verticales metier. Son architecture en applications Django specialisees permet de faire cohabiter un noyau retail classique avec des activites de terrain comme la station-service, le gaz, l'huile, la laverie et l'entretien automobile.

Pour un lecteur non technique, il faut retenir que le projet sert de plateforme unifiee de pilotage des operations. Pour un lecteur technique ou fonctionnel, il faut retenir que cette unification repose sur un noyau Django solide, une administration personnalisee, des applications bien separees par domaine et une structure de deploiement deja prete pour la production.