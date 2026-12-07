from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, render

from courses.models import Course

from .models import Faculty


def faculty_list(request):
    faculty_members = Faculty.objects.filter(is_active=True).prefetch_related(
        Prefetch(
            "courses",
            queryset=Course.objects.filter(is_active=True).select_related("category"),
            to_attr="active_courses",
        )
    )
    context = {
        "page_title": "Our faculty",
        "body_class": "page-faculty",
        "faculty_members": faculty_members,
    }
    return render(request, "faculty/faculty_list.html", context)


def faculty_detail(request, slug):
    faculty_member = get_object_or_404(
        Faculty.objects.prefetch_related(
            Prefetch(
                "courses",
                queryset=Course.objects.filter(is_active=True).select_related(
                    "category"
                ),
                to_attr="active_courses",
            )
        ),
        slug=slug,
        is_active=True,
    )
    return render(
        request,
        "faculty/faculty_detail.html",
        {
            "page_title": faculty_member.name,
            "body_class": "page-faculty-detail",
            "faculty": faculty_member,
        },
    )
