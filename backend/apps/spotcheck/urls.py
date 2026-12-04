from django.urls import path

from apps.spotcheck import views

urlpatterns = [
    path("api/v1/spot-check", views.spotcheck),
    path("api/v1/spot-check/decision", views.decision),
    path("api/v1/accuracy", views.accuracy),
    path("api/v1/safeguards", views.safeguards),
]
