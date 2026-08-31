# 🔒 Instructions de Déploiement - Configuration de Sécurité Stricte

## Résumé des changements

Les mesures de sécurité suivantes ont été implémentées:

✅ Blocage complet des moteurs de recherche (robots.txt + headers)
✅ Authentification obligatoire sur TOUTES les pages
✅ HTTPS forcé (redirection 80→443)
✅ Headers HTTP de sécurité stricte
✅ Blocage des fichiers sensibles
✅ Sessions sécurisées (HttpOnly, Secure, SameSite)
✅ Content Security Policy strict
✅ Protection XSS, CSRF, Clickjacking

---

## Étapes de déploiement

### 1️⃣ Synchroniser les fichiers modifiés au VPS

**Depuis votre machine locale:**

```bash
cd /Users/sohn/SoluVente

# Copier les fichiers modifiés au VPS
scp -r SoluVente/settings.py root@5szq.l.time4vps.cloud:/opt/SoluVente/SoluVente/
scp -r SoluVente/middleware.py root@5szq.l.time4vps.cloud:/opt/SoluVente/SoluVente/
scp -r deploy/nginx/default.conf root@5szq.l.time4vps.cloud:/opt/SoluVente/deploy/nginx/
scp staticfiles/robots.txt root@5szq.l.time4vps.cloud:/opt/SoluVente/staticfiles/
scp .env.example root@5szq.l.time4vps.cloud:/opt/SoluVente/
scp SECURITY.md root@5szq.l.time4vps.cloud:/opt/SoluVente/
scp deploy-secure.sh root@5szq.l.time4vps.cloud:/opt/SoluVente/
```

### 2️⃣ Connectez-vous au VPS et terminez la configuration

**SSH au VPS:**

```bash
ssh root@5szq.l.time4vps.cloud
cd /opt/SoluVente
```

### 3️⃣ Mettez à jour le fichier .env (CRUCIAL)

```bash
# Vérifier si .env existe
ls -la .env

# Si ce n'est pas le cas, copier depuis .env.example
cp .env.example .env

# Éditer le fichier et définir une clé secrète sécurisée
nano .env

# Dans l'éditeur, changer DJANGO_SECRET_KEY:
# Générer d'abord une clé (exécuter cette commande):
openssl rand -hex 64

# Copier le résultat (64 chars) dans .env pour DJANGO_SECRET_KEY
# Vérifier que les autres valeurs sont correctes:
#   DJANGO_DEBUG=False
#   DJANGO_ALLOWED_HOSTS=5szq.l.time4vps.cloud,localhost,127.0.0.1
#   DJANGO_CSRF_TRUSTED_ORIGINS=https://5szq.l.time4vps.cloud
```

### 4️⃣ Rendre le script exécutable et l'exécuter

```bash
chmod +x deploy-secure.sh
./deploy-secure.sh
```

Ce script automatiquement:
- Vérifie la configuration Django
- Collecte les fichiers statiques (y compris robots.txt)
- Redémarre les services Docker
- Vérifie les headers de sécurité
- Affiche le statut final

### 5️⃣ Créer un utilisateur admin (si première fois)

```bash
docker-compose exec web python manage.py createsuperuser
# Entrez votre email, username et password
```

### 6️⃣ Vérifications finales

```bash
# Voir le statut des services
docker-compose ps

# Voir les logs en temps réel
docker-compose logs -f

# Testez dans une autre session:
curl -I https://5szq.l.time4vps.cloud/admin/
# Doit retourner 302 (redirection vers login) ou 200 si connecté
```

---

## Vérifications de sécurité post-déploiement

Après quelques minutes, vérifiez que TOUT fonctionne:

```bash
# ☑️ 1. Robots.txt accessible et bloquant
curl -s https://5szq.l.time4vps.cloud/robots.txt
# Doit afficher: User-agent: *
#               Disallow: /

# ☑️ 2. Headers de sécurité présents
curl -I https://5szq.l.time4vps.cloud/
# Doit inclure:
#   X-Robots-Tag: noindex, nofollow, noarchive, noimageindex
#   X-Frame-Options: DENY
#   Strict-Transport-Security: max-age=31536000
#   Content-Security-Policy: ...

# ☑️ 3. HTTP redirige vers HTTPS
curl -I http://5szq.l.time4vps.cloud/
# Doit retourner: 301

# ☑️ 4. Admin page requiert l'authentification
curl -I https://5szq.l.time4vps.cloud/admin/
# Sans authentication: 302 (redirection vers login)
# Avec authentication: 200 (OK)

# ☑️ 5. Fichiers sensibles sont bloqués
curl -I https://5szq.l.time4vps.cloud/.env
curl -I https://5szq.l.time4vps.cloud/.git
# Doit retourner: 403 (Forbidden)

# ☑️ 6. Django check est OK
docker-compose exec web python manage.py check
# Doit afficher: System check identified no issues (0 silenced)
```

---

## Fichiers modifiés

### Core Files:
- **[SoluVente/settings.py]** - Ajout des configurations de sécurité Django
- **[SoluVente/middleware.py]** - Ajout du middleware SecurityHeadersMiddleware
- **[deploy/nginx/default.conf]** - Configuration SSL/TLS complete avec tous les headers

### Assets:
- **[staticfiles/robots.txt]** - Nouveau fichier bloquant l'indexation
- **[.env.example]** - Mise à jour avec commentaires de sécurité
- **[SECURITY.md]** - Documentation complète (ce fichier)
- **[deploy-secure.sh]** - Script automatisé de déploiement

---

## Troubleshooting

### Erreur: "DJANGO_SECRET_KEY must be set"
```bash
# Éditer .env et vérifier:
cat .env | grep DJANGO_SECRET_KEY
# Si vide ou avec "generate-a-secure-key", l'éditer
```

### Erreur: "Connection refused on port 443"
```bash
# Vérifier les certificats Let's Encrypt
ls -la /etc/letsencrypt/live/5szq.l.time4vps.cloud/

# Si manquants, les générer:
docker-compose exec certbot certbot certonly --webroot -w /var/www/certbot -d 5szq.l.time4vps.cloud
```

### Erreur: "Nginx container keeps restarting"
```bash
# Vérifier la syntaxe nginx
docker-compose exec nginx nginx -t

# Voir les erreurs détaillées
docker-compose logs nginx --tail=50
```

### Headers de sécurité manquants
```bash
# Recharger nginx
docker-compose exec nginx nginx -s reload

# Ou redémarrer complètement
docker-compose restart nginx
```

---

## Sécurité en production - Rappels importants

⚠️ **JAMAIS en production:**
- ❌ Ne pas exposer le SECRET_KEY
- ❌ Ne pas autoriser DEBUG=True
- ❌ Ne pas accepter les requêtes d'étrangers
- ❌ Ne pas partager le .env
- ❌ Ne pas oublier les certifications SSL

✅ **TOUJOURS en production:**
- ✅ Utiliser HTTPS forcé
- ✅ Exiger l'authentification
- ✅ Bloquer les robots
- ✅ Maintenir les backups réguliers
- ✅ Monitorer les logs
- ✅ Renouveler les certificats

---

## Support

En cas de problème:
1. Consultez les logs: `docker-compose logs -f`
2. Vérifiez SECURITY.md pour plus de détails
3. Redémarrez les services: `docker-compose restart`
4. Si blocage: `docker-compose down && docker-compose up -d --build`

---

**✅ Une fois déployé, votre application SoluVente sera:**
- ✅ Invisible aux moteurs de recherche
- ✅ Entièrement sécurisée en HTTPS
- ✅ Accessibles UNIQUEMENT avec authentification
- ✅ Protégée contre les attaques courantes
- ✅ Prête pour une utilisation en production

