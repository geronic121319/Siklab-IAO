from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create or update the placeholder admin/admin user in SQLite for local dashboard testing."

    def handle(self, *args, **options):
        User = get_user_model()
        user, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@siklab.aio",
                "is_staff": True,
                "is_superuser": True,
                "is_active": True,
            },
        )
        if not user.email:
            user.email = "admin@siklab.aio"
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.set_password("admin")
        user.save()

        verb = "Created" if created else "Updated"
        self.stdout.write(
            self.style.SUCCESS(
                f"{verb} placeholder user 'admin' (email: {user.email})."
            )
        )
