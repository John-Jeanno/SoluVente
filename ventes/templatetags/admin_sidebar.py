from django import template
from django.contrib import admin
from django.contrib.admin.templatetags.admin_list import items_for_result, result_headers
from django.urls import NoReverseMatch, reverse

register = template.Library()


@register.simple_tag(takes_context=True)
def admin_app_list(context):
    """Return the list of admin apps visible to the current user.

    This is used to render a consistent sidebar across all admin pages.
    """
    request = context.get('request')
    if request is None:
        return []

    try:
        apps = admin.site.get_app_list(request)

        order = {
            'achats': 10,
            'carburant': 20,
            'gaz': 25,
            'clients': 30,
            'codes': 40,
            'comptabilite': 50,
            'huile': 55,
            'inventaire': 60,
            'laverie': 65,
            'entretien': 66,
            'tresorerie': 70,
            'vendeurs': 80,
            'ventes': 90,
            'exports': 100,
            'webapi': 110,
            'auth': 1000,
        }

        return sorted(
            apps,
            key=lambda app: (order.get(app.get('app_label', ''), 900), app.get('name', '').lower()),
        )
    except Exception:
        # Fallback: empty list if something goes wrong
        return []


@register.simple_tag(takes_context=True)
def get_admin_app_stats(context):
    """Return admin app stats if available in context (defensive fallback)."""
    return context.get('app_stats', [])


@register.simple_tag
def get_admin_filter_groups(cl):
    """Expose list filter metadata so templates can render select-based filters."""
    hidden_titles = {
        ('achats', 'purchaseorder'): {'Fournisseur'},
    }

    groups = []

    for spec in getattr(cl, 'filter_specs', []):
        title = getattr(spec, 'title', '')
        if title in hidden_titles.get((cl.opts.app_label, cl.opts.model_name), set()):
            continue

        groups.append({
            'title': title,
            'choices': list(spec.choices(cl)),
        })

    return groups


@register.simple_tag
def get_admin_search_placeholder(cl):
    """Return a search placeholder close to the historical per-module wording."""
    mapping = {
        ('achats', 'purchaseorder'): 'Rechercher commande, fournisseur, statut...',
        ('inventaire', 'product'): 'Rechercher nom, catégorie, code-barres...',
        ('inventaire', 'lot'): 'Rechercher nom, catégorie, code-barres...',
        ('inventaire', 'stock'): 'Rechercher nom, catégorie, code-barres...',
        ('inventaire', 'mouvementstock'): 'Rechercher nom, catégorie, code-barres...',
        ('entretien', 'entretienvehicule'): 'Rechercher véhicule, référence, type, statut...',
        ('laverie', 'lavagevehicule'): 'Rechercher...',
        ('vendeurs', 'caissesession'): 'Rechercher...',
        ('ventes', 'sale'): 'Rechercher client, vendeur, numéro...',
        ('ventes', 'saleitem'): 'Rechercher client, vendeur, numéro...',
    }

    return mapping.get((cl.opts.app_label, cl.opts.model_name), 'Rechercher...')


@register.inclusion_tag('admin/includes/generic_result_table.html', takes_context=True)
def render_admin_result_table(context, cl):
    """Render a reusable, styled admin result table with row numbers and actions."""
    request = context.get('request')
    opts = cl.opts
    page_num = max(getattr(cl, 'page_num', 1), 1)
    base_index = ((page_num - 1) * getattr(cl, 'list_per_page', 100)) + 1

    headers = list(result_headers(cl))
    rows = []

    for offset, obj in enumerate(cl.result_list):
        change_url = ''
        delete_url = ''

        try:
            if request is None or cl.model_admin.has_change_permission(request, obj):
                change_url = reverse(f'admin:{opts.app_label}_{opts.model_name}_change', args=[obj.pk])
        except NoReverseMatch:
            change_url = ''

        try:
            if request is None or cl.model_admin.has_delete_permission(request, obj):
                delete_url = reverse(f'admin:{opts.app_label}_{opts.model_name}_delete', args=[obj.pk])
        except NoReverseMatch:
            delete_url = ''

        rows.append({
            'index': base_index + offset,
            'cells': list(items_for_result(cl, obj, None)),
            'change_url': change_url,
            'delete_url': delete_url,
        })

    return {
        'cl': cl,
        'headers': headers,
        'rows': rows,
        'colspan': len(headers) + 2,
    }
