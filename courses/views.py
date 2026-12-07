from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .forms import CourseFilterForm
from .models import Course, CourseCategory


def course_list(request):
    filter_form = CourseFilterForm(request.GET or None)
    courses = Course.objects.filter(is_active=True).select_related(
        "category", "instructor"
    )

    if filter_form.is_valid():
        query = filter_form.cleaned_data.get("q")
        category = filter_form.cleaned_data.get("category")
        level = filter_form.cleaned_data.get("level")
        mode = filter_form.cleaned_data.get("mode")
        sort = filter_form.cleaned_data.get("sort")

        if query:
            courses = courses.filter(
                Q(title__icontains=query)
                | Q(short_description__icontains=query)
                | Q(description__icontains=query)
                | Q(category__name__icontains=query)
                | Q(instructor__name__icontains=query)
            )
        if category:
            courses = courses.filter(category=category)
        if level:
            courses = courses.filter(level=level)
        if mode:
            courses = courses.filter(mode=mode)

        if sort == "fee_low":
            courses = courses.order_by("fee", "title")
        elif sort == "fee_high":
            courses = courses.order_by("-fee", "title")
        elif sort == "newest":
            courses = courses.order_by("-created_at", "title")

    paginator = Paginator(courses, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    querystring = request.GET.copy()
    querystring.pop("page", None)
    context = {
        "page_title": "Courses & fees",
        "body_class": "page-courses",
        "filter_form": filter_form,
        "categories": CourseCategory.objects.filter(is_active=True),
        "page_obj": page_obj,
        "courses": page_obj.object_list,
        "course_count": paginator.count,
        "active_category": filter_form.cleaned_data.get("category")
        if filter_form.is_valid()
        else None,
        "active_level": filter_form.cleaned_data.get("level")
        if filter_form.is_valid()
        else "",
        "querystring": querystring.urlencode(),
    }
    return render(request, "courses/course_list.html", context)


def course_detail(request, slug):
    course = get_object_or_404(
        Course.objects.select_related("category", "instructor"), slug=slug, is_active=True
    )
    modules = course.modules.all()
    outcomes = course.outcomes.all()
    related_courses = (
        Course.objects.filter(is_active=True, category=course.category)
        .exclude(pk=course.pk)
        .select_related("category", "instructor")[:3]
    )
    if len(related_courses) < 2:
        related_courses = (
            Course.objects.filter(is_active=True)
            .exclude(pk=course.pk)
            .select_related("category", "instructor")[:3]
        )

    return render(
        request,
        "courses/course_detail.html",
        {
            "page_title": course.title,
            "body_class": "page-course-detail",
            "course": course,
            "modules": modules,
            "outcomes": outcomes,
            "related_courses": related_courses,
        },
    )
