from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify


def validate_meet_link(value):
    if not value.startswith("https://meet.google.com/"):
        raise ValidationError("Use a Google Meet link starting with https://meet.google.com/")


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class CourseQuerySet(models.QuerySet):
    def published(self):
        return self.filter(is_published=True)


class Course(models.Model):
    class Level(models.TextChoices):
        BEGINNER = "beginner", "Beginner"
        INTERMEDIATE = "intermediate", "Intermediate"
        ADVANCED = "advanced", "Advanced"

    class Format(models.TextChoices):
        PROGRAM = "program", "Multi-week program"
        WORKSHOP = "workshop", "Workshop"

    title = models.CharField(max_length=140)
    slug = models.SlugField(max_length=160, unique=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="courses")
    tagline = models.CharField(max_length=200)
    description = models.TextField()
    outcomes = models.TextField(blank=True, help_text="One learning outcome per line.")
    audience = models.TextField(blank=True, help_text="Who it's for. One point per line.")
    instructor_name = models.CharField(max_length=120)
    instructor_bio = models.CharField(max_length=300, blank=True)
    level = models.CharField(max_length=20, choices=Level.choices, default=Level.BEGINNER)
    format = models.CharField(max_length=20, choices=Format.choices, default=Format.PROGRAM)
    duration_label = models.CharField(max_length=60, help_text='e.g. "6 weeks" or "2 hours"')
    price_inr = models.PositiveIntegerField("price (₹)", help_text="Whole rupees, GST inclusive. 0 = free.")
    original_price_inr = models.PositiveIntegerField(
        "original price (₹)", null=True, blank=True, help_text="Optional struck-through price."
    )
    seats = models.PositiveIntegerField(null=True, blank=True, help_text="Leave blank for unlimited.")
    is_featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    accent = models.CharField(
        max_length=10, choices=[("purple", "Purple"), ("orange", "Orange")], default="purple"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CourseQuerySet.as_manager()

    class Meta:
        ordering = ["-is_featured", "title"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:160]
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("courses:detail", args=[self.slug])

    @property
    def is_free(self):
        return self.price_inr == 0

    @property
    def outcome_list(self):
        return [line.strip() for line in self.outcomes.splitlines() if line.strip()]

    @property
    def audience_list(self):
        return [line.strip() for line in self.audience.splitlines() if line.strip()]

    def upcoming_sessions(self):
        return self.sessions.filter(ends_at__gte=timezone.now())

    def next_session(self):
        return self.upcoming_sessions().first()

    def seats_taken(self):
        return self.enrolments.exclude(status=Enrolment.Status.CANCELLED).count()

    def seats_left(self):
        if self.seats is None:
            return None
        return max(self.seats - self.seats_taken(), 0)


class Session(models.Model):
    """One live class held on Google Meet."""

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="sessions")
    title = models.CharField(max_length=160)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    meet_link = models.URLField(
        blank=True, validators=[validate_meet_link],
        help_text="Shown only to students with a confirmed enrolment.",
    )
    notes = models.TextField(blank=True, help_text="Optional agenda or prep, visible to enrolled students.")

    class Meta:
        ordering = ["starts_at"]

    def __str__(self):
        return f"{self.course.title}: {self.title}"

    def clean(self):
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError({"ends_at": "End time must be after the start time."})

    @property
    def is_live(self):
        now = timezone.now()
        return self.starts_at - timedelta(minutes=15) <= now <= self.ends_at

    @property
    def is_past(self):
        return self.ends_at < timezone.now()


class Enrolment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending confirmation"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enrolments")
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="enrolments")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    message = models.TextField(blank=True, help_text="Optional note from the student.")
    admin_note = models.TextField(blank=True, help_text="Internal only, e.g. payment reference.")
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "course"], name="unique_enrolment_per_course"),
        ]

    def __str__(self):
        return f"{self.user} → {self.course} ({self.get_status_display()})"

    @property
    def is_confirmed(self):
        return self.status == self.Status.CONFIRMED

    def confirm(self):
        self.status = self.Status.CONFIRMED
        self.confirmed_at = timezone.now()
        self.save(update_fields=["status", "confirmed_at"])
