#!/bin/bash
# Vérifie pourquoi gaz/huile n'apparaissent pas dans la sidebar admin sur le VPS.
# Usage: bash check-vps-gaz-huile.sh

set -e

VPS="root@5szq.l.time4vps.cloud"

echo "=== 1) Vérification fichiers sur l'hôte VPS (/opt/SoluVente) ==="
ssh "$VPS" "grep -n \"gaz-shortcut\\|huile-shortcut\\|Gestion du gaz\\|Gestion de l'huile\" /opt/SoluVente/templates/admin/base.html || true"

echo ""
echo "=== 2) Vérification fichiers dans le conteneur web ==="
ssh "$VPS" "cd /opt/SoluVente && docker-compose exec -T web sh -c 'grep -n \"gaz-shortcut\\|huile-shortcut\\|Gestion du gaz\\|Gestion de l'\"'\"'\"'huile\" /app/templates/admin/base.html || true'"

echo ""
echo "=== 3) Vérification apps installées dans Django (conteneur web) ==="
ssh "$VPS" "cd /opt/SoluVente && docker-compose exec -T web python manage.py shell -c \"from django.conf import settings; print('gaz' in settings.INSTALLED_APPS, 'huile' in settings.INSTALLED_APPS)\""

echo ""
echo "=== 4) Vérification apps enregistrées dans admin ==="
ssh "$VPS" "cd /opt/SoluVente && docker-compose exec -T web python manage.py shell -c \"from django.contrib import admin; labels=sorted({m._meta.app_label for m in admin.site._registry}); print('gaz' in labels, 'huile' in labels); print([x for x in labels if x in ['carburant','gaz','huile']])\""

echo ""
echo "=== 5) Vérification contenu HTML rendu de /admin/ ==="
ssh "$VPS" "curl -ks https://5szq.l.time4vps.cloud/admin/ | grep -n \"Gestion du gaz\\|Gestion de l'huile\\|gaz-shortcut\\|huile-shortcut\" || true"

echo ""
echo "=== Fin du diagnostic ==="
