from django import template

register = template.Library()


@register.filter
def fcfa(value):
    """
    Formate un nombre en devise FCFA avec séparateur d'espace.
    Exemple: 12345.67 → 12 345,67 FCFA
    """
    try:
        amount = float(value)
    except (ValueError, TypeError):
        return value
    
    # Formater avec 2 décimales
    formatted = f"{amount:,.2f}"
    
    # Remplacer les séparateurs selon la locale française
    # Virgule pour décimales, espace pour milliers
    formatted = formatted.replace(',', '|TEMP|')  # Temp placeholder
    formatted = formatted.replace('.', ',')  # Décimale
    formatted = formatted.replace('|TEMP|', ' ')  # Milliers
    
    return f"{formatted} FCFA"


@register.filter
def fcfa_amount(value):
    """
    Formate un nombre en devise FCFA sans le symbole.
    Exemple: 12345.67 → 12 345,67
    """
    try:
        amount = float(value)
    except (ValueError, TypeError):
        return value
    
    # Formater avec 2 décimales
    formatted = f"{amount:,.2f}"
    
    # Remplacer les séparateurs selon la locale française
    formatted = formatted.replace(',', '|TEMP|')
    formatted = formatted.replace('.', ',')
    formatted = formatted.replace('|TEMP|', ' ')
    
    return formatted