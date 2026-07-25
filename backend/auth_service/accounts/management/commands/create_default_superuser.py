# Step: Auto-create superuser on first startup
# Creates default admin if no superuser exists yet
import os
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User


class Command(BaseCommand):
    help = "Create default superuser if none exists (for Docker first-run)"

    def handle(self, *args, **options):
        if User.objects.filter(is_superuser=True).exists():
            self.stdout.write(self.style.WARNING("Superuser already exists — skipping"))
            return

        username = os.getenv("ADMIN_USERNAME", "admin")
        email = os.getenv("ADMIN_EMAIL", "admin@stockbot.local")
        password = os.getenv("ADMIN_PASSWORD", "admin12345")

        User.objects.create_superuser(
            username=username,
            email=email,
            password=password,
            first_name="Admin",
            last_name="User",
        )

        self.stdout.write(self.style.SUCCESS(
            f"Superuser created:\n"
            f"  Username: {username}\n"
            f"  Email:    {email}\n"
            f"  Password: {password}\n"
            f"\n"
            f"  Django Admin: http://localhost:8000/admin/"
        ))
