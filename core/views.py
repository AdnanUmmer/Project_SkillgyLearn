from django.shortcuts import render

from courses.models import Category, Course


def home(request):
    courses = Course.objects.published().select_related("category")
    return render(request, "core/home.html", {
        "featured": courses.filter(is_featured=True)[:2],
        "courses": courses[:6],
        "categories": Category.objects.filter(courses__is_published=True).distinct(),
    })
