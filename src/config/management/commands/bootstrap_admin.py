from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the initial development superuser if no administrator exists."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Admin bootstrap is restricted to DEBUG development environments.")

        user_model = get_user_model()
        existing_user = user_model.objects.filter(
            username=settings.BOOTSTRAP_ADMIN_USERNAME
        ).first()
        if existing_user:
            if not existing_user.is_superuser:
                raise CommandError(
                    "The configured administrator username already belongs to a non-admin user."
                )
            self.stdout.write("An administrator already exists; credentials were left unchanged.")
            return

        if user_model.objects.filter(is_superuser=True).exists():
            self.stdout.write("An administrator already exists; no additional account was created.")
            return

        user_model.objects.create_superuser(
            username=settings.BOOTSTRAP_ADMIN_USERNAME,
            email="",
            password=settings.BOOTSTRAP_ADMIN_PASSWORD,
        )
        self.stdout.write("Development administrator created.")
