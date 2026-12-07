from django.urls import path

from . import views

app_name = "admissions"

urlpatterns = [
    path("enquire/", views.enquiry, name="enquiry"),
    path("enquiry/received/", views.enquiry_success, name="success"),
]
