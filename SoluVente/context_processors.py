from django.conf import settings


def currency_context(request):
    """
    Ajoute les paramètres de devise au contexte de tous les templates.
    """
    return {
        'CURRENCY_CODE': getattr(settings, 'CURRENCY_CODE', 'XOF'),
        'CURRENCY_SYMBOL': getattr(settings, 'CURRENCY_SYMBOL', 'FCFA'),
        'DECIMAL_SEPARATOR': getattr(settings, 'DECIMAL_SEPARATOR', ','),
        'THOUSANDS_SEPARATOR': getattr(settings, 'THOUSANDS_SEPARATOR', ' '),
    }
