# SoluVente

SoluVente est une plateforme Django de gestion multi-activites orientee retail, station-service et services automobiles. Le projet centralise, dans une meme application, l'exploitation terrain, la vente, les stocks, la tresorerie, la comptabilite, les ressources humaines et plusieurs services annexes autour du vehicule.

## Positionnement

Le perimetre actuel couvre notamment :

- la gestion de boutique et de point de vente ;
- l'inventaire multi-entrepots ;
- les achats et fournisseurs ;
- la comptabilite et la tresorerie ;
- les clients, cartes de fidelite et coupons ;
- l'exploitation carburant ;
- le gaz et les huiles ;
- les vendeurs, pompistes et sessions de caisse ;
- la laverie automobile ;
- l'entretien vehicule et l'atelier ;
- la GRH et la paie ;
- les exports et l'API REST.

L'application est configuree pour un contexte francophone avec devise XOF/FCFA et fuseau Africa/Dakar.

## Modules actifs

### Commerce et relation client

- Inventaire : produits, categories, entrepots, rayons, stocks, mouvements, lots.
- Ventes : POS, paniers, paiements, factures, avoirs, ventes par agent.
- Clients : fiches clients, cartes de fidelite, coupons, newsletters, remises par niveau.
- Achats : fournisseurs, commandes, receptions, factures et paiements fournisseurs.
- Codes : generation EAN-13 et etiquettes.
- Exports : extractions CSV/Excel des donnees operationnelles.

### Finance et pilotage

- Comptabilite : plan comptable, journaux, ecritures, comptes bancaires, taxes.
- Tresorerie : encaissements, decaissements, previsions et rapprochements bancaires.
- GRH : employes, contrats, pointages, conges, paie et bulletins PDF.

### Station-service et operations terrain

- Carburant : citernes, pompes, approvisionnements, ventes carburant, releves journaliers.
- Gaz : formats de bouteilles, stocks pleins/vides, ventes, recharges et releves.
- Huile : lubrifiants, approvisionnements, ventes et reporting quotidien.
- Vendeurs : comptes agents, commissions, sessions de caisse, suivi des ventes par agent.

### Services automobiles

- Laverie : proprietaires, vehicules, categories, tarifs, lavages et rapports par laveur.
- Entretien : techniciens, types d'entretien, ordres de travail, affectations, pieces consommees, bons de sortie atelier et deduction de stock.

### Integration

- Web API : exposition REST sur plusieurs domaines fonctionnels pour integration tierce.

## Stack technique

- Python 3.12+
- Django 6.0.3
- Django REST Framework 3.16.1
- SQLite par defaut
- PostgreSQL recommande pour la production
- Gunicorn + Nginx pour le deploiement conteneurise
- Docker et Docker Compose v2 via la commande `docker compose`

## Installation locale

### Prerequis

- Python 3.12 ou plus recent
- pip
- environnement virtuel recommande

### Demarrage rapide

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py reset_admin_password
python manage.py runserver 0.0.0.0:8001
```

Acces utiles :

- application : http://127.0.0.1:8001/
- administration : http://127.0.0.1:8001/admin/

## Jeux de donnees de demonstration

Le projet contient plusieurs commandes pour alimenter rapidement l'environnement de test.

```bash
python manage.py seed_all_demo_data
python manage.py seed_comptabilite
python manage.py seed_entretien_demo
python manage.py init_vendeurs
python manage.py create_test_products
python manage.py create_test_customers
```

Notes :

- `seed_all_demo_data` couvre la majorite des applications metier.
- `seed_entretien_demo` cree un jeu cible pour l'atelier et la maintenance vehicule.
- `reset_admin_password` initialise ou reinitialise le superutilisateur `admin` pour un usage de demonstration. Changez ce mot de passe hors environnement de dev/demo.

## Commandes utiles

```bash
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py test
python manage.py test entretien
python manage.py generate_barcodes --count=50
python manage.py collectstatic --noinput
```

## Deploiement Docker sur VPS

Les fichiers de deploiement fournis incluent :

- Dockerfile
- docker-compose.yml
- .env.example
- deploy/nginx/default.conf
- docker-entrypoint.sh

### Preparation

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-plugin git
sudo systemctl enable --now docker
```

### Deploiement

```bash
git clone <repository-url> /opt/SoluVente
cd /opt/SoluVente
cp .env.example .env
docker compose up -d --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py collectstatic --noinput
docker compose exec web python manage.py check
```

### Administration courante

```bash
docker compose ps
docker compose logs -f web
docker compose logs -f nginx
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py seed_entretien_demo
docker compose exec web python manage.py seed_all_demo_data --quiet
```

### Variables et configuration a verifier

Avant passage en production, verifier au minimum :

- `DJANGO_DEBUG`
- `DJANGO_SECRET_KEY`
- `DJANGO_ALLOWED_HOSTS`
- `DJANGO_CSRF_TRUSTED_ORIGINS`
- `PRODUCTION_SITE_URL`

## Verification recommandee apres modification

Pour une verification rapide apres ajout de fonctionnalites ou migration :

```bash
python manage.py check
python manage.py test entretien
python manage.py test SoluVente.tests.AdminTemplateRegressionTests
```

Selon le module touche, lancer ensuite les tests applicatifs specifiques concernes.

## Documentation complementaire

Des documents fonctionnels et commerciaux sont disponibles a la racine du projet, notamment :

- `PRESENTATION_PROJET_SOLUVENTE.md`
- `PRESENTATION_SOLUVENTE_STATION_SERVICE.md`
- `CONTRAT_ACQUISITION_LOGICIEL_SOLUVENTE.md`
- `CONDITIONS_GENERALES_UTILISATION_SOLUVENTE.md`

## Etat du projet

SoluVente est aujourd'hui structure comme une plateforme metier modulaire unique, adaptee aussi bien a un commerce de detail qu'a une station-service multi-activites avec services automobiles.
