import re

from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User

PW = "a-very-Strong-pass1"


class RateLimitTests(TestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_user(email="p@example.com", password=PW)

    def test_login_locks_after_repeated_failures_even_with_right_password(self):
        url = reverse("accounts:login")
        for _ in range(8):
            self.assertEqual(self.client.post(url, {"username": "p@example.com", "password": "wrong"}).status_code, 200)
        r = self.client.post(url, {"username": "p@example.com", "password": PW})
        self.assertEqual(r.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_lockout_is_per_email_not_bypassed_by_spoofed_ip(self):
        url = reverse("accounts:login")
        for i in range(8):
            self.client.post(url, {"username": "p@example.com", "password": "wrong"}, HTTP_X_FORWARDED_FOR=f"10.0.0.{i}")
        r = self.client.post(url, {"username": "p@example.com", "password": PW}, HTTP_X_FORWARDED_FOR="10.9.9.9")
        self.assertEqual(r.status_code, 429)

    def test_successful_login_resets_counter(self):
        url = reverse("accounts:login")
        for _ in range(5):
            self.client.post(url, {"username": "p@example.com", "password": "wrong"})
        self.assertEqual(self.client.post(url, {"username": "p@example.com", "password": PW}).status_code, 302)


class PasswordResetTests(TestCase):
    def setUp(self):
        cache.clear()
        User.objects.create_user(email="p@example.com", password="old-Password-123", first_name="Priya")

    def test_full_reset_flow(self):
        r = self.client.post(reverse("accounts:password_reset"), {"email": "P@example.com"})
        self.assertRedirects(r, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(r"https?://\S+", mail.outbox[0].body).group(0)
        path = link.split("testserver", 1)[1]
        r = self.client.get(path, follow=True)
        self.assertContains(r, "Choose a new password")
        r = self.client.post(r.redirect_chain[-1][0], {"new_password1": PW, "new_password2": PW})
        self.assertRedirects(r, reverse("accounts:password_reset_complete"))
        self.assertTrue(User.objects.get().check_password(PW))

    def test_unknown_email_sends_nothing_but_looks_the_same(self):
        r = self.client.post(reverse("accounts:password_reset"), {"email": "nobody@example.com"})
        self.assertRedirects(r, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 0)

    def test_reset_requests_are_limited(self):
        for _ in range(5):
            self.client.post(reverse("accounts:password_reset"), {"email": "p@example.com"})
        self.assertEqual(self.client.post(reverse("accounts:password_reset"), {"email": "p@example.com"}).status_code, 429)


class EnsureAdminTests(TestCase):
    def test_creates_once_and_never_changes_existing(self):
        with self.settings():
            import os
            os.environ.update(ADMIN_EMAIL="Boss@Example.com", ADMIN_PASSWORD=PW)
            try:
                call_command("ensure_admin", stdout=open("/dev/null", "w"))
                u = User.objects.get(email="boss@example.com")
                self.assertTrue(u.is_superuser and u.is_staff)
                os.environ["ADMIN_PASSWORD"] = "different-Pass-999"
                call_command("ensure_admin", stdout=open("/dev/null", "w"))
                self.assertTrue(User.objects.get().check_password(PW))
            finally:
                os.environ.pop("ADMIN_EMAIL"); os.environ.pop("ADMIN_PASSWORD")

    def test_rejects_weak_password(self):
        import os
        os.environ.update(ADMIN_EMAIL="a@example.com", ADMIN_PASSWORD="12345")
        try:
            with self.assertRaises(CommandError):
                call_command("ensure_admin", stdout=open("/dev/null", "w"))
        finally:
            os.environ.pop("ADMIN_EMAIL"); os.environ.pop("ADMIN_PASSWORD")


class PublicPagesTests(TestCase):
    @override_settings(CONTACT_EMAIL="help@example.com")
    def test_legal_pages_and_health(self):
        self.assertContains(self.client.get(reverse("core:privacy")), "help@example.com")
        self.assertContains(self.client.get(reverse("core:terms")), "Google Meet")
        self.assertJSONEqual(self.client.get(reverse("core:healthz")).content, {"status": "ok"})
