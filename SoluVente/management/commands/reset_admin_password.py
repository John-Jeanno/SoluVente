from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = 'Reset admin superuser password to Test-1234'

    def handle(self, *args, **options):
        User = get_user_model()

        # Try to get the admin user
        try:
            admin_user = User.objects.get(username='admin')
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR('Superuser "admin" does not exist. Creating it...')
            )
            admin_user = User.objects.create_superuser(
                username='admin',
                email='admin@example.com',
                password='Test-1234'
            )
            self.stdout.write(
                self.style.SUCCESS('Superuser "admin" created with password "Test-1234"')
            )
            return

        # Reset password
        admin_user.set_password('Test-1234')
        admin_user.save()

        self.stdout.write(
            self.style.SUCCESS('Superuser "admin" password reset to "Test-1234"')
        )