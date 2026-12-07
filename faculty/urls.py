from django.urls import path

from . import views

app_name = "faculty"

urlpatterns = [
    path("", views.faculty_list, name="list"),
    path("<slug:slug>/", views.faculty_detail, name="detail"),
]
