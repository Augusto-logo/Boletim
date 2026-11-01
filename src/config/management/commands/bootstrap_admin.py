from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the initial development superuser if no administrator exists."

    def handle(self, *args, **options):
        user_model = get_user_model()
        username_collision = user_model.objects.filter(
            username__iexact=settings.BOOTSTRAP_ADMIN_USERNAME
        ).first()
        if username_collision and username_collision.role != user_model.Role.ADMINISTRATOR:
            raise CommandError(
                "The configured administrator username already belongs to a non-admin user."
            )
        if user_model.objects.filter(role=user_model.Role.ADMINISTRATOR).exists():
            self.stdout.write("An administrator already exists; no additional account was created.")
            return

        if len(settings.BOOTSTRAP_ADMIN_PASSWORD) < 4:
            raise CommandError(
                "Configure a bootstrap administrator password with at least 4 characters."
            )

        try:
            user_model.objects.create_superuser(
                username=settings.BOOTSTRAP_ADMIN_USERNAME,
                password=settings.BOOTSTRAP_ADMIN_PASSWORD,
                display_name=settings.BOOTSTRAP_ADMIN_USERNAME,
            )
        except Exception as error:
            raise CommandError("Could not create the configured administrator.") from error
        self.stdout.write("Development administrator created.")
