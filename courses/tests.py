from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from courses.models import Category, Course, Enrolment, Session
from courses.templatetags.skillgy import inr

MEET = "https://meet.google.com/abc-defg-hij"


class Base(TestCase):
    def setUp(self):
        self.cat = Category.objects.create(name="Artificial Intelligence")
        self.other = Category.objects.create(name="Digital Marketing")
        self.course = Course.objects.create(
            title="AI Mastery", category=self.cat, tagline="t", description="d",
            instructor_name="X", duration_label="8 weeks", price_inr=24999, seats=2,
        )
        self.dm = Course.objects.create(
            title="DM", category=self.other, tagline="t", description="d",
            instructor_name="X", duration_label="6 weeks", price_inr=100,
        )
        now = timezone.now()
        self.session = Session.objects.create(
            course=self.course, title="Week 1", starts_at=now + timedelta(days=1),
            ends_at=now + timedelta(days=1, hours=2), meet_link=MEET,
        )
        self.user = User.objects.create_user(email="a@example.com", password="pw-Strong-123", first_name="A")


class InrFilterTests(TestCase):
    def test_indian_grouping(self):
        self.assertEqual(inr(499), "₹499")
        self.assertEqual(inr(24999), "₹24,999")
        self.assertEqual(inr(124999), "₹1,24,999")
        self.assertEqual(inr(12345678), "₹1,23,45,678")
        self.assertEqual(inr(0), "Free")


class CatalogueTests(Base):
    def test_filter_by_category(self):
        r = self.client.get(reverse("courses:list"), {"category": self.other.slug})
        self.assertContains(r, "DM")
        self.assertNotContains(r, "AI Mastery</h3>")

    def test_unpublished_hidden(self):
        self.dm.is_published = False
        self.dm.save()
        self.assertEqual(self.client.get(self.dm.get_absolute_url()).status_code, 404)
        self.assertNotContains(self.client.get(reverse("courses:list")), "DM</h3>")


class EnquireInsteadOfPriceTests(Base):
    def setUp(self):
        super().setUp()
        self.course.is_featured = True
        self.course.save()

    @override_settings(CONTACT_EMAIL="hello@example.com")
    def test_no_prices_on_any_page(self):
        for url in [reverse("core:home"), reverse("courses:list"), self.course.get_absolute_url()]:
            r = self.client.get(url)
            self.assertNotContains(r, "₹", msg_prefix=url)
            self.assertNotContains(r, "24,999", msg_prefix=url)
            self.assertContains(r, "Enquire now", msg_prefix=url)

    @override_settings(CONTACT_EMAIL="hello@example.com")
    def test_detail_enquire_button_emails_with_course_name(self):
        r = self.client.get(self.course.get_absolute_url())
        self.assertContains(r, 'href="mailto:hello@example.com?subject=Enquiry%3A%20AI%20Mastery&amp;body=')

    @override_settings(CONTACT_EMAIL="hello@example.com")
    def test_no_purchase_buttons(self):
        anon = self.client.get(self.course.get_absolute_url())
        self.client.force_login(self.user)
        logged_in = self.client.get(self.course.get_absolute_url())
        for r in (anon, logged_in):
            for text in ("Request my seat", "Sign up to enrol", "Batch full", "payment"):
                self.assertNotContains(r, text)
            self.assertContains(r, "Enquire now")

    @override_settings(CONTACT_EMAIL="")
    def test_no_mailto_without_contact_email(self):
        self.assertNotContains(self.client.get(self.course.get_absolute_url()), "mailto:")


class MeetLinkVisibilityTests(Base):
    def test_anonymous_never_sees_link(self):
        r = self.client.get(self.course.get_absolute_url())
        self.assertNotContains(r, MEET)
        self.assertNotContains(r, reverse("courses:join", args=[self.session.pk]))

    def test_pending_cannot_join(self):
        Enrolment.objects.create(user=self.user, course=self.course)
        self.client.force_login(self.user)
        self.assertNotContains(self.client.get(self.course.get_absolute_url()), MEET)
        self.assertEqual(self.client.get(reverse("courses:join", args=[self.session.pk])).status_code, 404)

    def test_confirmed_can_join(self):
        Enrolment.objects.create(user=self.user, course=self.course).confirm()
        self.client.force_login(self.user)
        self.assertContains(self.client.get(self.course.get_absolute_url()), reverse("courses:join", args=[self.session.pk]))
        r = self.client.get(reverse("courses:join", args=[self.session.pk]))
        self.assertRedirects(r, MEET, fetch_redirect_response=False)
        self.assertContains(self.client.get(reverse("courses:dashboard")), "Join on Google Meet")

    def test_confirmed_on_other_course_cannot_join(self):
        Enrolment.objects.create(user=self.user, course=self.dm).confirm()
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("courses:join", args=[self.session.pk])).status_code, 404)

    def test_anonymous_join_redirects_to_login(self):
        r = self.client.get(reverse("courses:join", args=[self.session.pk]))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("accounts:login"), r["Location"])

    def test_meet_link_validation(self):
        s = Session(course=self.course, title="x", starts_at=timezone.now(), ends_at=timezone.now() + timedelta(hours=1),
                    meet_link="https://evil.example.com/x")
        with self.assertRaises(ValidationError):
            s.full_clean()


class EnrolmentTests(Base):
    def test_enrol_requires_login_and_post(self):
        url = reverse("courses:enrol", args=[self.course.slug])
        self.assertEqual(self.client.post(url).status_code, 302)
        self.assertFalse(Enrolment.objects.exists())
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(url).status_code, 405)

    def test_enrol_creates_pending_once(self):
        self.client.force_login(self.user)
        url = reverse("courses:enrol", args=[self.course.slug])
        self.client.post(url, {"message": "Weekend batch please"})
        self.client.post(url)
        e = Enrolment.objects.get()
        self.assertEqual(e.status, Enrolment.Status.PENDING)
        self.assertEqual(e.message, "Weekend batch please")

    def test_cancelled_can_re_request(self):
        Enrolment.objects.create(user=self.user, course=self.course, status=Enrolment.Status.CANCELLED)
        self.client.force_login(self.user)
        self.client.post(reverse("courses:enrol", args=[self.course.slug]))
        self.assertEqual(Enrolment.objects.get().status, Enrolment.Status.PENDING)

    def test_full_batch_rejected(self):
        for i in range(2):
            u = User.objects.create_user(email=f"u{i}@example.com", password="x")
            Enrolment.objects.create(user=u, course=self.course)
        self.client.force_login(self.user)
        self.client.post(reverse("courses:enrol", args=[self.course.slug]))
        self.assertFalse(Enrolment.objects.filter(user=self.user).exists())


class AuthTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()

    def test_signup_logs_in_and_normalises(self):
        r = self.client.post(reverse("accounts:signup"), {
            "first_name": "Priya", "email": "Priya@Example.com", "phone": "+91 98765 43210",
            "password1": "a-very-Strong-pass1", "password2": "a-very-Strong-pass1",
        })
        self.assertRedirects(r, reverse("courses:dashboard"))
        u = User.objects.get()
        self.assertEqual(u.email, "priya@example.com")
        self.assertEqual(u.phone, "+919876543210")

    def test_signup_rejects_bad_phone(self):
        r = self.client.post(reverse("accounts:signup"), {
            "first_name": "P", "email": "p@example.com", "phone": "12345",
            "password1": "a-very-Strong-pass1", "password2": "a-very-Strong-pass1",
        })
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.exists())

    def test_signup_ignores_offsite_next(self):
        r = self.client.post(reverse("accounts:signup"), {
            "first_name": "P", "email": "p@example.com", "phone": "9876543210",
            "password1": "a-very-Strong-pass1", "password2": "a-very-Strong-pass1", "next": "https://evil.com/",
        })
        self.assertRedirects(r, reverse("courses:dashboard"))

    def test_login_case_insensitive_email(self):
        User.objects.create_user(email="p@example.com", password="a-very-Strong-pass1")
        r = self.client.post(reverse("accounts:login"), {"username": "P@Example.com", "password": "a-very-Strong-pass1"})
        self.assertRedirects(r, reverse("courses:dashboard"))

    def test_dashboard_requires_login(self):
        self.assertEqual(self.client.get(reverse("courses:dashboard")).status_code, 302)


class SmokeTests(TestCase):
    def test_seed_and_pages_render(self):
        call_command("seed_courses", stdout=open("/dev/null", "w"))
        Course.objects.filter(slug="ai-mastery").update(price_inr=1)
        call_command("seed_courses", stdout=open("/dev/null", "w"))  # no-op: must not overwrite edits
        self.assertEqual(Course.objects.get(slug="ai-mastery").price_inr, 1)
        call_command("seed_courses", "--force", stdout=open("/dev/null", "w"))
        self.assertEqual(Course.objects.get(slug="ai-mastery").price_inr, 24999)
        self.assertEqual(Course.objects.count(), 7)
        for url in [reverse("core:home"), reverse("courses:list"), reverse("accounts:signup"), reverse("accounts:login"),
                    reverse("courses:detail", args=["ai-mastery"])]:
            self.assertEqual(self.client.get(url).status_code, 200, url)
