from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.contrib import admin
from django.test import TestCase
from django.urls import reverse
from django.conf import settings

from gaz.models import FormatBouteilleGaz, VenteGaz
from huile.models import ProduitHuile, VenteHuile


class SeedAllDemoDataTests(TestCase):
    def test_seed_command_populates_gaz_and_huile_models(self):
        call_command('seed_all_demo_data', quiet=True)

        self.assertGreaterEqual(FormatBouteilleGaz.objects.count(), 2)
        self.assertGreaterEqual(VenteGaz.objects.count(), 2)
        self.assertGreaterEqual(ProduitHuile.objects.count(), 2)
        self.assertGreaterEqual(VenteHuile.objects.count(), 2)


class AdminTemplateRegressionTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin_user = user_model.objects.create_superuser(
            username='admin_test',
            email='admin@example.com',
            password='testpass123',
        )

    def test_admin_login_uses_custom_template(self):
        response = self.client.get(reverse('admin:login'))

        self.assertContains(response, 'Connexion à l\'administration')
        self.assertContains(response, 'SE CONNECTER')
        self.assertContains(response, 'SoluVente')

    def test_admin_index_contains_dynamic_gaz_huile_without_shortcut_duplicates(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(reverse('admin:index'))
        content = response.content.decode('utf-8')

        self.assertIn('data-app-label="gaz"', content)
        self.assertIn('data-app-label="huile"', content)
        self.assertEqual(content.count('data-app-label="gaz"'), 1)
        self.assertEqual(content.count('data-app-label="huile"'), 1)
        self.assertNotIn('gaz-shortcut', content)
        self.assertNotIn('huile-shortcut', content)

    def test_all_declared_admin_templates_exist(self):
        template_base = settings.BASE_DIR / 'templates'
        missing_templates = []

        for model, model_admin in admin.site._registry.items():
            for attr in ('change_list_template', 'change_form_template'):
                template_name = getattr(model_admin, attr, None)
                if not template_name:
                    continue

                template_path = template_base / template_name
                if not template_path.exists():
                    missing_templates.append(
                        f'{model._meta.app_label}.{model.__name__}:{attr}:{template_name}'
                    )

        self.assertEqual(missing_templates, [], '\n'.join(missing_templates))

    def test_all_admin_changelists_render_without_server_error(self):
        self.client.force_login(self.admin_user)

        failures = []
        for model in admin.site._registry:
            opts = model._meta
            response = self.client.get(reverse(f'admin:{opts.app_label}_{opts.model_name}_changelist'))
            if response.status_code >= 500:
                failures.append(f'{opts.app_label}.{opts.model_name}:{response.status_code}')

        self.assertEqual(failures, [], '\n'.join(failures))

    def test_custom_admin_change_forms_render_without_server_error(self):
        self.client.force_login(self.admin_user)

        failures = []
        for model, model_admin in admin.site._registry.items():
            if not getattr(model_admin, 'change_form_template', None):
                continue

            opts = model._meta
            response = self.client.get(reverse(f'admin:{opts.app_label}_{opts.model_name}_add'))
            if response.status_code >= 500:
                failures.append(f'{opts.app_label}.{opts.model_name}:{response.status_code}')

        self.assertEqual(failures, [], '\n'.join(failures))

    def test_admin_uses_html5_date_widget_for_date_fields(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(reverse('admin:grh_employee_add'))

        self.assertEqual(response.status_code, 200)
        form = response.context['adminform'].form
        self.assertEqual(form.fields['birth_date'].widget.input_type, 'date')
        self.assertEqual(form.fields['hire_date'].widget.input_type, 'date')

    def test_admin_uses_html5_datetime_widget_for_datetime_fields(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(reverse('admin:carburant_pompeaffectation_add'))

        self.assertEqual(response.status_code, 200)
        form = response.context['adminform'].form
        self.assertEqual(form.fields['start_time'].widget.input_type, 'datetime-local')
        self.assertEqual(form.fields['end_time'].widget.input_type, 'datetime-local')

    def test_admin_date_widget_patch_applies_to_custom_modelform(self):
        self.client.force_login(self.admin_user)

        response = self.client.get(reverse('admin:tresorerie_bankreconciliation_add'))

        self.assertEqual(response.status_code, 200)
        form = response.context['adminform'].form
        self.assertEqual(form.fields['statement_date'].widget.input_type, 'date')
