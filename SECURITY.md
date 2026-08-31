# 🔒 Configuration de Sécurité Stricte - SoluVente

## Vue d'ensemble
L'application SoluVente a été configurée avec des mesures de sécurité très strictes pour garantir qu'elle reste entièrement privée et inaccessible via les moteurs de recherche.

## Mesures de sécurité implémentées

### 1. **Blocage des moteurs de recherche**
- ✅ Fichier `robots.txt` : Refuse l'accès à tous les robots
- ✅ Header `X-Robots-Tag: noindex, nofollow, noarchive, noimageindex`
- ✅ Configuration nginx : Headers supplémentaires pour les moteurs de recherche
- **Résultat :** Aucun moteur de recherche ne peut indexer votre site

### 2. **Protection HTTPS / SSL**
- ✅ Certificats Let's Encrypt avec renouvellement automatique
- ✅ Redirection forcée HTTP → HTTPS (code 301)
- ✅ Strict-Transport-Security header (HSTS)
- ✅ SSL/TLS 1.2+ uniquement (pas de versions obsolètes)
- **Résultat :** Toute transmission de données est chiffrée

### 3. **Authentification obligatoire**
- ✅ Middleware Django qui force la connexion sur TOUTES les pages
- ✅ Excepté: `/login/` et `/static/` (assets)
- ✅ Sessions sécurisées (HttpOnly, Secure, SameSite=Strict)
- **Résultat :** Impossible d'accéder sans credentials valides

### 4. **Headers HTTP de sécurité**
```
X-Robots-Tag: noindex, nofollow, noarchive, noimageindex  # Pas d'indexation
X-Frame-Options: DENY                                      # Pas d'iframes
X-Content-Type-Options: nosniff                            # Pas de sniffing
Referrer-Policy: no-referrer                               # Pas de referrer
Content-Security-Policy: ...                              # Content sécurisé
Strict-Transport-Security: max-age=31536000               # Force HTTPS
```

### 5. **Blocage des accès sensibles**
- ✅ Fichiers cachés (`.env`, `.git`, etc.) : HTTP 403
- ✅ Robots.txt : Bloqué explicitement
- ✅ Admin panel : Authentification requise
- ✅ API : Authentification requise
- **Résultat :** Aucune fuite d'information confidentielle

### 6. **Protection au niveau Nginx**
- ✅ Blocage des fichiers sensibles
- ✅ Limite de taille : 25 MB max par requête
- ✅ Headers supplémentaires à chaque réponse
- ✅ Caching sécurisé pour les static files (7 jours)

### 7. **Protections Django**
- ✅ CSRF tokens validés strictement
- ✅ SQL injection : Protected via ORM
- ✅ XSS protection : Via template escaping
- ✅ Clickjacking : Interdit via X-Frame-Options
- ✅ Content-Type sniffing : Interdit

## Architecture de sécurité

```
Internet
   ↓
Nginx (Port 443 - HTTPS)
   ├─ Applique headers de sécurité
   ├─ Vérifie X-Robots-Tag
   ├─ Force HTTPS
   └─ Proxy vers Django (Port 8000)
   ↓
Django (Gunicorn)
   ├─ Middleware SecurityHeadersMiddleware
   ├─ Middleware VendeurAuthenticationMiddleware
   ├─ Authentication middleware Django
   └─ Accessibilité admin uniquement
```

## Checklist de vérification

Après déploiement, vérifiez que TOUT fonctionne correctement:

```bash
# 1. Vérifier robots.txt
wget -q -O - https://5szq.l.time4vps.cloud/robots.txt
# Doit montrer: User-agent: * \n Disallow: /

# 2. Vérifier les headers de sécurité
curl -I https://5szq.l.time4vps.cloud/
# Doit inclure: X-Robots-Tag, X-Frame-Options, Strict-Transport-Security, etc.

# 3. Vérifier HTTPS redirect
curl -I http://5szq.l.time4vps.cloud/
# Doit répondre: 301 (redirection vers HTTPS)

# 4. Vérifier l'authentification requise
curl https://5szq.l.time4vps.cloud/admin/
# Doit répondre: 302 (redirection vers login) si pas connecté

# 5. Vérifier les fichiers sensibles
curl https://5szq.l.time4vps.cloud/.env
curl https://5szq.l.time4vps.cloud/.git
# Doit répondre: 403 (Forbidden)
```

## Variables d'environnement critically

Vous DEVEZ définir sur le VPS dans le fichier `.env`:

```bash
# Générer une clé sécurisée
openssl rand -hex 64  # Copier le résultat dans DJANGO_SECRET_KEY

# Configuration obligatoire
DJANGO_SECRET_KEY=<résultat-de-openssl>
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=5szq.l.time4vps.cloud,localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=https://5szq.l.time4vps.cloud
```

## Commandes d'administration sécurisées

```bash
# Sur le VPS, accéder à l'application
cd /opt/SoluVente

# Créer un utilisateur admin (une seule fois)
docker-compose exec web python manage.py createsuperuser

# Voir les logs (en temps réel)
docker-compose logs -f

# Redémarrer l'application
docker-compose restart

# Renouveler les certificats SSL
docker-compose exec certbot certbot renew --quiet
```

## Limitations intentionnelles (c'est normal !)

❌ **Pas d'indexation** par Google, Bing, etc.
❌ **Pas accessible** depuis les moteurs de recherche
❌ **Pas de Web crawling** possible
❌ **Pas d'accès anonyme** (authentification requise)
❌ **Pas de fichiers publics** (tout est protégé)

Cela est INTENTIONNEL pour que votre application reste privée et sécurisée.

## Support et dépannage

Si vous vérifiez un point et qu'il ne fonctionne pas comme prévu:

```bash
# Vérifier les erreurs nginx
docker-compose logs nginx --tail=100

# Vérifier les erreurs Django
docker-compose logs web --tail=100

# Vérifier la configuration Django
docker-compose exec web python manage.py check

# Revalidate the security headers
docker-compose restart
```

---
**Statut:** 🟢 Application sécurisée et prête pour production
**Dernière mise à jour:** 26 mars 2026
