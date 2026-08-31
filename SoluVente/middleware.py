from django.shortcuts import redirect
from django.urls import reverse
from django.http import HttpResponseForbidden


class SecurityHeadersMiddleware:
    """
    Middleware qui ajoute les headers de sécurité pour empêcher l'indexation
    et le scraping par les robots.
    """
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        # Empêcher l'indexation par les moteurs de recherche
        response['X-Robots-Tag'] = 'noindex, nofollow, noarchive, noimageindex'
        response['X-Frame-Options'] = 'DENY'
        response['X-Content-Type-Options'] = 'nosniff'
        # Nécessaire pour que Django CSRF en HTTPS puisse valider le Referer sur les formulaires.
        response['Referrer-Policy'] = 'same-origin'
        return response


class VendeurAuthenticationMiddleware:
    """
    Middleware qui gère l'authentification vendeur.
    - Si pas connecté: redirection vers /vendeur/login/
    - Si connecté: restriction d'accès aux routes vendeur uniquement
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        # Routes accessibles pour les vendeurs connectés
        self.vendeur_allowed_paths = [
            '/vendeur/',
            '/pos/',
            '/restaurant/',
        ]
        # Routes qui ne déclenchent pas la redirection (assets, login)
        self.exclude_paths = [
            '/static/',
            '/media/',
            '/__debug__/',
            '/vendeur/login/',
            '/login/',
            '/admin/',
            '/accounting/resume-mensuel/',
            '/pos/print_receipt/',
        ]
    
    def __call__(self, request):
        path = request.path
        
        # Ne pas vérifier pour les assets statiques, la page de login ou la page d'accueil
        if path == '/' or any(path.startswith(exclude) for exclude in self.exclude_paths):
            return self.get_response(request)
        
        # Vérifier si c'est un utilisateur Django authentifié (admin/superuser)
        if request.user.is_authenticated:
            # Utilisateur Django connecté - accès complet
            response = self.get_response(request)
            return response
        
        # Vérifier si c'est une session vendeur
        vendeur_id = request.session.get('vendeur_id')
        
        if vendeur_id:
            # C'est un vendeur connecté - vérifier l'accès aux routes
            is_allowed = any(path.startswith(allowed) for allowed in self.vendeur_allowed_paths)
            
            if not is_allowed:
                # Accès refusé, rediriger vers le dashboard vendeur
                return redirect('vendeur_dashboard')
        else:
            # Pas connecté - redirection vers la page de login
            return redirect('vendeur_login')
        
        response = self.get_response(request)
        return response
