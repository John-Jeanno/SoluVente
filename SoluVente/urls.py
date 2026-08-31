"""
URL configuration for SoluVente project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect
from views import dashboard, login_view, models_dashboard

# Charger les personnalisations admin (stats, etc)
import SoluVente.admin

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', lambda request: redirect('admin:index'), name='dashboard'),
    path('login/', login_view, name='login'),
    path('models/', models_dashboard, name='models_dashboard'),
    path('pos/', include('ventes.urls')),
    path('vendeur/', include('vendeurs.urls')),
    path('accounting/', include('comptabilite.urls')),
    path('tresorerie/', include('tresorerie.urls')),
    path('codes/', include('codes.urls')),
    path('api/', include('webapi.urls')),
    path('exports/', include('exports.urls')),
    path('achats/', include('achats.urls')),
    path('carburant/', include('carburant.urls')),
    path('laverie/', include('laverie.urls')),
    path('entretien/', include('entretien.urls')),
    path('restaurant/', include('restaurant.urls')),
    path('gaz/', include('gaz.urls')),
    path('huile/', include('huile.urls')),
    path('grh/', include('grh.urls')),
]

# Servir les fichiers statiques et médias en développement
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
