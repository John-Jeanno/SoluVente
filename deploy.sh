#!/bin/bash
# Script de déploiement pour SoluVente
# Configure l'environnement et initialise la base de données

set -e  # Exit on any error

echo "🚀 Déploiement de SoluVente..."

# Vérifier si l'environnement virtuel existe
if [ ! -d ".venv" ]; then
    echo "📦 Création de l'environnement virtuel..."
    python3 -m venv .venv
fi

# Activer l'environnement virtuel
echo "🔧 Activation de l'environnement virtuel..."
source .venv/bin/activate

# Installer les dépendances
echo "📚 Installation des dépendances..."
pip install -r requirements.txt

# Appliquer les migrations
echo "🗄️ Migration de la base de données..."
python3 manage.py migrate

# Réinitialiser le mot de passe admin
echo "👤 Configuration du superuser admin..."
python3 manage.py reset_admin_password

# Collecter les fichiers statiques
echo "📁 Collecte des fichiers statiques..."
python3 manage.py collectstatic --noinput

echo "✅ Déploiement terminé!"
echo ""
echo "🔑 Accès admin:"
echo "   URL: http://localhost:8001/admin/"
echo "   Login: admin"
echo "   Password: Test-1234"
echo ""
echo "🚀 Lancer le serveur avec: python3 manage.py runserver 0.0.0.0:8001"