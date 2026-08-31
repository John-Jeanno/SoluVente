#!/bin/bash
# Diagnostic prod: vérifier le template admin réellement utilisé
# Usage: bash diag-prod-admin-template.sh

set -euo pipefail

VPS="root@5szq.l.time4vps.cloud"

ssh "$VPS" 'bash -s' <<'EOF'
set -euo pipefail

if [ -d /opt/SoluVente ]; then
  APP_DIR=/opt/SoluVente
else
  echo "[ERREUR] /opt/SoluVente introuvable sur le VPS"
  exit 1
fi

cd "$APP_DIR"

echo "=== A) Infos de base ==="
echo "PWD=$PWD"
if command -v docker-compose >/dev/null 2>&1; then
  DC="docker-compose"
else
  DC="docker compose"
fi
echo "Compose command: $DC"
$DC ps

echo
echo "=== B) Fichier template sur l'hote ==="
if [ -f templates/admin/base.html ]; then
  echo "OK: templates/admin/base.html existe"
  grep -n "gaz-shortcut\|huile-shortcut\|app_label == 'gaz'\|app_label == 'huile'" templates/admin/base.html || true
else
  echo "[ERREUR] templates/admin/base.html manquant"
fi

echo
echo "=== C) Template reel charge par Django dans le conteneur ==="
TEMPLATE_PATH=$($DC exec -T web python manage.py shell -c "from django.template.loader import get_template; t=get_template('admin/base.html'); print(t.origin.name)")
echo "Template origin: $TEMPLATE_PATH"

echo
echo "=== D) Contenu du template dans le conteneur ==="
$DC exec -T web sh -lc "grep -n 'gaz-shortcut\|huile-shortcut\|app_label == '\''gaz'\''\|app_label == '\''huile'\''' '$TEMPLATE_PATH' || true"

echo
echo "=== E) Verification HTML rendu /admin/ ==="
curl -ks https://5szq.l.time4vps.cloud/admin/ | grep -n "gaz-shortcut\|huile-shortcut\|Gestion du gaz\|Gestion de l'huile" || true

echo
echo "=== Diagnostic termine ==="
EOF
