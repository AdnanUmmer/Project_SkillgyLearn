from django.contrib import admin, messages
from django.utils import timezone

from .models import Category, Course, Enrolment, Session


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "order"]
    list_editable = ["order"]
    prepopulated_fields = {"slug": ["name"]}


class SessionInline(admin.TabularInline):
    model = Session
    extra = 1
    fields = ["title", "starts_at", "ends_at", "meet_link"]


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "format", "price_inr", "is_featured", "is_published", "confirmed_count", "pending_count"]
    list_filter = ["category", "format", "level", "is_published", "is_featured"]
    list_editable = ["is_featured", "is_published"]
    search_fields = ["title", "tagline", "instructor_name"]
    prepopulated_fields = {"slug": ["title"]}
    inlines = [SessionInline]
    fieldsets = (
        (None, {"fields": ("title", "slug", "category", "tagline", "description")}),
        ("Details", {"fields": ("outcomes", "audience", "level", "format", "duration_label", "accent")}),
        ("Instructor", {"fields": ("instructor_name", "instructor_bio")}),
        ("Pricing & seats", {"fields": ("price_inr", "original_price_inr", "seats")}),
        ("Visibility", {"fields": ("is_published", "is_featured")}),
    )

    @admin.display(description="Confirmed")
    def confirmed_count(self, obj):
        return obj.enrolments.filter(status=Enrolment.Status.CONFIRMED).count()

    @admin.display(description="Pending")
    def pending_count(self, obj):
        return obj.enrolments.filter(status=Enrolment.Status.PENDING).count()


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ["title", "course", "starts_at", "ends_at", "has_link"]
    list_filter = ["course"]
    date_hierarchy = "starts_at"
    search_fields = ["title", "course__title"]

    @admin.display(boolean=True, description="Meet link")
    def has_link(self, obj):
        return bool(obj.meet_link)


@admin.register(Enrolment)
class EnrolmentAdmin(admin.ModelAdmin):
    list_display = ["user", "user_phone", "course", "status", "created_at", "confirmed_at"]
    list_filter = ["status", "course"]
    search_fields = ["user__email", "user__first_name", "user__phone", "course__title"]
    readonly_fields = ["created_at", "confirmed_at", "message"]
    autocomplete_fields = ["user"]
    actions = ["confirm_selected", "cancel_selected"]

    @admin.display(description="Mobile")
    def user_phone(self, obj):
        return obj.user.phone

    def save_model(self, request, obj, form, change):
        if obj.status == Enrolment.Status.CONFIRMED and not obj.confirmed_at:
            obj.confirmed_at = timezone.now()
        super().save_model(request, obj, form, change)

    @admin.action(description="Confirm selected enrolments")
    def confirm_selected(self, request, queryset):
        n = queryset.exclude(status=Enrolment.Status.CONFIRMED).update(
            status=Enrolment.Status.CONFIRMED, confirmed_at=timezone.now()
        )
        self.message_user(request, f"Confirmed {n} enrolment(s).", messages.SUCCESS)

    @admin.action(description="Cancel selected enrolments")
    def cancel_selected(self, request, queryset):
        n = queryset.update(status=Enrolment.Status.CANCELLED)
        self.message_user(request, f"Cancelled {n} enrolment(s).", messages.WARNING)


admin.site.site_header = "Skillgy Learn admin"
admin.site.site_title = "Skillgy admin"
admin.site.index_title = "Courses, sessions & enrolments"
