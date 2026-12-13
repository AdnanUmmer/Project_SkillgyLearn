from django.urls import path

from . import views

app_name = "courses"

urlpatterns = [
    path("courses/", views.course_list, name="list"),
    path("courses/<slug:slug>/", views.course_detail, name="detail"),
    path("courses/<slug:slug>/enrol/", views.enrol, name="enrol"),
    path("sessions/<int:pk>/join/", views.join_session, name="join"),
    path("dashboard/", views.dashboard, name="dashboard"),
]
