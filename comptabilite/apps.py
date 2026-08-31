from django.apps import AppConfig


class ComptabiliteConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'comptabilite'

    def ready(self):
        """
        Enregistre les signaux Django lors de l'initialisation de l'application
        Automatise la création des écritures comptables
        """
        import comptabilite.signals  # noqa - enregistre les signaux
        from .signals import connect_supplier_payment_signal
        
        # Connecte le signal de paiement fournisseur s'il existe
        connect_supplier_payment_signal()
