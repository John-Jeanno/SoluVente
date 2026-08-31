from django.urls import path

from . import views

app_name = "carburant"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("pos/", views.pos, name="pos"),
    path("approvisionnements/", views.approvisionnements, name="approvisionnements"),
    path("rapport-journalier/", views.rapport_journalier_pompe_print, name="rapport_journalier_pompe_print"),
    path("rapport-pompistes/", views.rapport_pompistes, name="rapport_pompistes"),
    path("api/pompe/<int:pompe_id>/", views.api_pompe_info, name="api_pompe_info"),
]
