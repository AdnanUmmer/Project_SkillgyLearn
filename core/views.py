from django.db import connection
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache

from courses.models import Category, Course


def home(request):
    courses = Course.objects.published().select_related("category")
    return render(request, "core/home.html", {
        "featured": courses.filter(is_featured=True)[:2],
        "courses": courses[:6],
        "categories": Category.objects.filter(courses__is_published=True).distinct(),
    })


def privacy(request):
    return render(request, "core/privacy.html")


def terms(request):
    return render(request, "core/terms.html")


@never_cache
def healthz(request):
    """Used by the host's health checks: confirms the app and database respond."""
    with connection.cursor() as cur:
        cur.execute("SELECT 1")
    return JsonResponse({"status": "ok"})
