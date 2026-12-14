"""Create the first admin account from environment variables, once.

Reads ADMIN_EMAIL, ADMIN_PASSWORD and (optionally) ADMIN_FIRST_NAME.
If an account with that email already exists, nothing is changed, so it is
safe to run on every deploy. After the first deploy you can delete
ADMIN_PASSWORD from the host's settings.
"""

import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the admin account from ADMIN_EMAIL / ADMIN_PASSWORD if it doesn't exist yet."

    def handle(self, *args, **options):
        User = get_user_model()
        email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        password = os.environ.get("ADMIN_PASSWORD", "")
        if not email:
            self.stdout.write("ADMIN_EMAIL not set; skipping admin creation.")
            return
        if User.objects.filter(email__iexact=email).exists():
            self.stdout.write(f"Admin {email} already exists; leaving it unchanged.")
            return
        if not password:
            raise CommandError("ADMIN_PASSWORD must be set to create the admin account.")
        try:
            validate_password(password)
        except ValidationError as e:
            raise CommandError("ADMIN_PASSWORD is too weak: " + " ".join(e.messages))
        User.objects.create_superuser(email=email, password=password,
                                      first_name=os.environ.get("ADMIN_FIRST_NAME", "Admin"))
        self.stdout.write(self.style.SUCCESS(f"Created admin {email}."))
