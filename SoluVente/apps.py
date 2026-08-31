from django.apps import AppConfig


class SoluventeConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'SoluVente'
    verbose_name = 'SoluVente'
    
    def ready(self):
        """Charger les personnalisations admin au démarrage."""
        import SoluVente.admin
        from django.contrib import admin
        from django.contrib.admin.views.main import ChangeList
        from django import forms
        from django.db import models

        allowed_per_page_values = {31, 40, 50, 75, 100, 200}


        if not getattr(admin.ModelAdmin, '_soluvente_per_page_patched', False):
            def get_list_per_page(self, request):
                raw_value = request.GET.get('per_page')
                if raw_value:
                    if raw_value == 'all':
                        queryset_count = self.get_queryset(request).count()
                        return max(31, queryset_count)
                    try:
                        parsed = int(raw_value)
                        if parsed in allowed_per_page_values:
                            return parsed
                    except (TypeError, ValueError):
                        pass
                return 31

            def get_changelist_instance(self, request):
                list_display = self.get_list_display(request)
                list_display_links = self.get_list_display_links(request, list_display)
                if self.get_actions(request):
                    list_display = ['action_checkbox', *list_display]
                sortable_by = self.get_sortable_by(request)
                changelist_class = self.get_changelist(request)
                try:
                    list_per_page = self.get_list_per_page(request)
                except (AttributeError, TypeError, ValueError):
                    list_per_page = 31

                return changelist_class(
                    request,
                    self.model,
                    list_display,
                    list_display_links,
                    self.get_list_filter(request),
                    self.date_hierarchy,
                    self.get_search_fields(request),
                    self.get_list_select_related(request),
                    list_per_page,
                    self.list_max_show_all,
                    self.list_editable,
                    self,
                    sortable_by,
                    self.search_help_text,
                )

            # Exclure les paramètres techniques de pagination des lookup admin.
            original_get_filters_params = ChangeList.get_filters_params

            def get_filters_params(self, params=None):
                params = original_get_filters_params(self, params)
                for key in ('per_page', 'page', 'e'):
                    params.pop(key, None)
                return params

            admin.ModelAdmin.get_list_per_page = get_list_per_page
            admin.ModelAdmin.get_changelist_instance = get_changelist_instance
            admin.ModelAdmin.list_per_page = 31
            ChangeList.get_filters_params = get_filters_params
            admin.ModelAdmin._soluvente_per_page_patched = True

        if getattr(admin.ModelAdmin, '_soluvente_date_widget_patched', False):
            return

        original_formfield_for_dbfield = admin.ModelAdmin.formfield_for_dbfield

        def build_widget_attrs(widget, input_type):
            attrs = dict(getattr(widget, 'attrs', {}))
            attrs['type'] = input_type
            attrs.setdefault('autocomplete', 'off')
            return attrs

        def prepend_input_format(default_formats, html5_format):
            formats = list(default_formats)
            if html5_format in formats:
                return formats
            return [html5_format, *formats]

        def formfield_for_dbfield(self, db_field, request, **kwargs):
            if isinstance(db_field, models.DateTimeField):
                html5_format = '%Y-%m-%dT%H:%M'
                kwargs.setdefault('form_class', forms.DateTimeField)
                kwargs.setdefault(
                    'widget',
                    forms.DateTimeInput(
                        attrs=build_widget_attrs(forms.DateTimeInput(), 'datetime-local'),
                        format=html5_format,
                    ),
                )
                kwargs.setdefault(
                    'input_formats',
                    prepend_input_format(forms.DateTimeField().input_formats, html5_format),
                )
            elif isinstance(db_field, models.DateField):
                html5_format = '%Y-%m-%d'
                kwargs.setdefault(
                    'widget',
                    forms.DateInput(
                        attrs=build_widget_attrs(forms.DateInput(), 'date'),
                        format=html5_format,
                    ),
                )
                kwargs.setdefault(
                    'input_formats',
                    prepend_input_format(forms.DateField().input_formats, html5_format),
                )

            formfield = original_formfield_for_dbfield(self, db_field, request, **kwargs)
            if formfield is None:
                return None

            return formfield

        admin.ModelAdmin.formfield_for_dbfield = formfield_for_dbfield
        admin.ModelAdmin._soluvente_date_widget_patched = True
