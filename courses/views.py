from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Prefetch
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Category, Course, Enrolment, Session


def course_list(request):
    categories = Category.objects.filter(courses__is_published=True).distinct()
    courses = Course.objects.published().select_related("category")
    active = request.GET.get("category", "")
    if active:
        courses = courses.filter(category__slug=active)
    return render(request, "courses/list.html", {
        "categories": categories,
        "courses": courses,
        "active_category": active,
    })


def _enrolment_for(user, course):
    if not user.is_authenticated:
        return None
    return Enrolment.objects.filter(user=user, course=course).first()


def course_detail(request, slug):
    course = get_object_or_404(Course.objects.published().select_related("category"), slug=slug)
    enrolment = _enrolment_for(request.user, course)
    can_join = request.user.is_staff or (enrolment is not None and enrolment.is_confirmed)
    return render(request, "courses/detail.html", {
        "course": course,
        "sessions": course.sessions.all(),
        "enrolment": enrolment,
        "can_join": can_join,
        "seats_left": course.seats_left(),
        "related": Course.objects.published().filter(category=course.category).exclude(pk=course.pk)[:3],
    })


@login_required
@require_POST
def enrol(request, slug):
    course = get_object_or_404(Course.objects.published(), slug=slug)
    with transaction.atomic():
        enrolment = Enrolment.objects.select_for_update().filter(user=request.user, course=course).first()
        if enrolment and enrolment.status != Enrolment.Status.CANCELLED:
            messages.info(request, "You've already requested a seat on this course.")
            return redirect(course)
        left = course.seats_left()
        if left is not None and left <= 0:
            messages.error(request, "Sorry, this batch is full. Message us to join the waitlist.")
            return redirect(course)
        note = request.POST.get("message", "").strip()[:1000]
        if enrolment:
            enrolment.status = Enrolment.Status.PENDING
            enrolment.message = note
            enrolment.confirmed_at = None
            enrolment.save()
        else:
            Enrolment.objects.create(user=request.user, course=course, message=note)
    messages.success(
        request,
        "Request received. Our team will call you within one working day to confirm your seat.",
    )
    return redirect("courses:dashboard")


@login_required
def join_session(request, pk):
    """Redirect to the Meet link only for confirmed students (or staff)."""
    session = get_object_or_404(Session.objects.select_related("course"), pk=pk)
    allowed = request.user.is_staff or Enrolment.objects.filter(
        user=request.user, course=session.course, status=Enrolment.Status.CONFIRMED
    ).exists()
    if not allowed:
        raise Http404
    if not session.meet_link:
        messages.info(request, "The Meet link for this session hasn't been added yet. Check back closer to the start.")
        return redirect("courses:dashboard")
    return redirect(session.meet_link)


@login_required
def dashboard(request):
    now = timezone.now()
    enrolments = (
        Enrolment.objects.filter(user=request.user)
        .exclude(status=Enrolment.Status.CANCELLED)
        .select_related("course", "course__category")
        .prefetch_related(Prefetch("course__sessions", queryset=Session.objects.order_by("starts_at")))
    )
    confirmed_ids = [e.course_id for e in enrolments if e.is_confirmed]
    upcoming = (
        Session.objects.filter(course_id__in=confirmed_ids, ends_at__gte=now)
        .select_related("course").order_by("starts_at")
    )
    return render(request, "courses/dashboard.html", {
        "enrolments": enrolments,
        "upcoming": upcoming,
        "next_session": upcoming.first(),
        "pending_count": sum(1 for e in enrolments if not e.is_confirmed),
    })
