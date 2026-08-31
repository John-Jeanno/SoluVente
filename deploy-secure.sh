#!/bin/bash
# Script de déploiement sécurisé pour SoluVente
# À exécuter sur le VPS après avoir synchronisé les fichiers

set -e  # Exit on error

echo "🔒 Déploiement sécurisé de SoluVente..."
echo "========================================"
cd /opt/SoluVente

# 1. Vérifier que .env existe et contient une clé secrète
echo "📋 Vérification de la configuration..."
if [ ! -f .env ]; then
    echo "❌ Erreur: fichier .env manquant!"
    echo "Créez-le à partir de .env.example et définissez DJANGO_SECRET_KEY"
    exit 1
fi

if grep -q "generate-a-secure-key" .env; then
    echo "❌ Erreur: DJANGO_SECRET_KEY doit être changée!"
    echo "Exécutez: openssl rand -hex 64"
    exit 1
fi

echo "✅ Configuration valide"

# 2. Vérifier Django
echo ""
echo "🔍 Vérification Django..."
docker-compose exec web python manage.py check
echo "✅ Django OK"

# 3. Collecter les fichiers statiques (y compris robots.txt)
echo ""
echo "📚 Collection des fichiers statiques..."
docker-compose exec web python manage.py collectstatic --noinput
echo "✅ Fichiers statiques OK"

# 4. Redémarrer les conteneurs
echo ""
echo "🔄 Redémarrage des services..."
docker-compose down
docker-compose up -d --build
echo "✅ Services redémarrés"

# 5. Attendre que les services soient prêts
echo ""
echo "⏳ Attente de la stabilité des services..."
sleep 5

# 6. Vérifier les headers de sécurité
echo ""
echo "🔐 Vérification des headers de sécurité..."
echo ""
echo "Headers présents:"
curl -s -I https://5szq.l.time4vps.cloud/admin/ | grep -i "x-robots-tag\|x-frame-options\|strict-transport\|x-content-type" || echo "⚠️  Certains headers peuvent être manquants"

# 7. Vérifier robots.txt
echo ""
echo "🤖 Vérification de robots.txt..."
curl -s https://5szq.l.time4vps.cloud/robots.txt | head -5
echo ""

# 8. Vérifier la redirection HTTPS
echo ""
echo "🔗 Vérification de la redirection HTTPS..."
HTTP_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" http://5szq.l.time4vps.cloud/)
if [ "$HTTP_RESPONSE" = "301" ]; then
    echo "✅ HTTP redirection vers HTTPS (301)"
else
    echo "⚠️  Code HTTP: $HTTP_RESPONSE (attendu: 301)"
fi

# 9. Vérification finale
echo ""
echo "✅ Déploiement terminé!"
echo ""
echo "📊 Statut des services:"
docker-compose ps
echo ""
echo "🔑 Pour créer un utilisateur admin:"
echo "   docker-compose exec web python manage.py createsuperuser"
echo ""
echo "📖 Pour consulter les logs:"
echo "   docker-compose logs -f"
echo ""
