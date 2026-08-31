#!/bin/bash
# Synchronise le code local vers le VPS et reconstruit le service web.
# Usage: bash sync-vps.sh [admin]

set -euo pipefail

VPS="root@5szq.l.time4vps.cloud"
REMOTE_PATH="/opt/SoluVente"
LOCAL_PATH="/Users/sohn/SoluVente"
DEPLOY_MODE="${1:-full}"

echo "[1/4] Synchronisation du code vers le VPS..."
if [ "$DEPLOY_MODE" = "admin" ]; then
  rsync -avz \
    "$LOCAL_PATH/templates/admin/" \
    "$VPS:$REMOTE_PATH/templates/admin/"

  rsync -avz \
    "$LOCAL_PATH/codes/admin.py" \
    "$VPS:$REMOTE_PATH/codes/admin.py"

  rsync -avz \
    "$LOCAL_PATH/SoluVente/settings.py" \
    "$VPS:$REMOTE_PATH/SoluVente/settings.py"

  rsync -avz \
    "$LOCAL_PATH/ventes/admin.py" \
    "$VPS:$REMOTE_PATH/ventes/admin.py"

  rsync -avz \
    "$LOCAL_PATH/ventes/templatetags/admin_sidebar.py" \
    "$VPS:$REMOTE_PATH/ventes/templatetags/admin_sidebar.py"
else
  rsync -avz --delete \
    --exclude ".venv" \
    --exclude "__pycache__" \
    --exclude "*.pyc" \
    --exclude "*.pyo" \
    --exclude ".pytest_cache" \
    --exclude "db.sqlite3" \
    --exclude "*.sqlite3" \
    --exclude ".git" \
    --exclude ".DS_Store" \
    --exclude "staticfiles" \
    "$LOCAL_PATH/" "$VPS:$REMOTE_PATH/"
fi

echo
echo "[2/4] Reconstruction et redéploiement sur le VPS..."
ssh "$VPS" 'bash -s' << 'EOF'
set -euo pipefail

cd /opt/SoluVente

if command -v docker-compose >/dev/null 2>&1; then
  DC="docker-compose"
else
  DC="docker compose"
fi

if [ -f .env ]; then
  perl -i.bak -pe 'if(/^DJANGO_SECRET_KEY=(.*)$/){$v=$1;$v=~s/\$\$/\$/g;$v=~s/\$/\$\$/g;$_="DJANGO_SECRET_KEY=$v\n"}' .env
fi

$DC build web
$DC up -d web nginx
$DC exec -T web python manage.py migrate --noinput
$DC exec -T web python manage.py collectstatic --noinput
EOF

echo
echo "[3/4] Vérification des doublons et du login sur le VPS..."
ssh "$VPS" 'bash -s' << 'EOF'
set -euo pipefail

cd /opt/SoluVente

if command -v docker-compose >/dev/null 2>&1; then
  DC="docker-compose"
else
  DC="docker compose"
fi

echo "--- Doublons sidebar ---"
grep -n "gaz-shortcut\|huile-shortcut" templates/admin/base.html || echo "OK: aucun doublon"

echo "--- Login custom ---"
curl -ks https://5szq.l.time4vps.cloud/admin/login/ | grep -n "Connexion à l'administration\|SE CONNECTER\|SoluVente" || echo "Attention: marqueurs login non trouvés"

echo "--- Fichiers Python critiques sur l'hôte ---"
grep -n "render_admin_result_table" ventes/templatetags/admin_sidebar.py
grep -n "codes_barcodeean13_change\|obj.labels.count" codes/admin.py
if grep -q "CustomValidator" SoluVente/settings.py; then
  echo "ERREUR: CustomValidator encore présent dans SoluVente/settings.py"
  exit 1
fi

echo "--- Fichiers Python critiques dans le conteneur web ---"
$DC exec -T web sh -lc "grep -n 'render_admin_result_table' /app/ventes/templatetags/admin_sidebar.py"
$DC exec -T web sh -lc "grep -n 'codes_barcodeean13_change\|obj.labels.count' /app/codes/admin.py"
if $DC exec -T web sh -lc "grep -q 'CustomValidator' /app/SoluVente/settings.py"; then
  echo "ERREUR: CustomValidator encore présent dans /app/SoluVente/settings.py"
  exit 1
fi
EOF

echo
echo "[4/4] Terminé. Vérifie maintenant https://5szq.l.time4vps.cloud/admin/ avec un rechargement forcé du navigateur."
