from django.apps import AppConfig


class VentesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ventes'

    def ready(self):
        # Import des signaux pour appliquer le programme de fidélité
        import ventes.signals  # noqa: F401
