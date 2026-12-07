from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.db.models import Avg, Count, Q
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from accounts.models import StudentProfile
from courses.models import Course, CourseCategory
from faculty.models import Faculty

from .forms import ContactForm
from .models import SiteSettings, Testimonial


def site_settings(request):
    return {
        "site": SiteSettings.load(),
        "nav_categories": CourseCategory.objects.filter(is_active=True)[:4],
    }


def home(request):
    site = SiteSettings.load()
    featured_courses = list(
        Course.objects.filter(is_active=True, is_featured=True)
        .select_related("category", "instructor")[:6]
    )
    if len(featured_courses) < 3:
        featured_courses = list(
            Course.objects.filter(is_active=True).select_related(
                "category", "instructor"
            )[:6]
        )

    testimonials = Testimonial.objects.filter(is_published=True).select_related(
        "course"
    )
    average_rating = testimonials.aggregate(value=Avg("rating"))["value"]

    context = {
        "page_title": "Career-focused courses & training",
        "body_class": "page-home",
        "featured_courses": featured_courses,
        "categories": CourseCategory.objects.filter(is_active=True)
        .annotate(course_count=Count("courses", filter=Q(courses__is_active=True)))
        .order_by("order", "name")[:6],
        "faculty_preview": Faculty.objects.filter(is_active=True)[:4],
        "testimonials": testimonials.order_by("-is_featured", "order")[:6],
        "stats": {
            "students": site.students_trained,
            "faculty": Faculty.objects.filter(is_active=True).count(),
            "courses": Course.objects.filter(is_active=True).count(),
            "graduates": site.alumni_count,
        },
        "student_count": StudentProfile.objects.count(),
        "average_rating": f"{average_rating:.1f}" if average_rating else "5.0",
    }
    return render(request, "core/home.html", context)


def about(request):
    site = SiteSettings.load()
    context = {
        "page_title": "About EduConnect",
        "body_class": "page-about",
        "faculty_preview": Faculty.objects.filter(is_active=True)[:4],
        "stats": {
            "students": site.students_trained,
            "faculty": Faculty.objects.filter(is_active=True).count(),
            "courses": Course.objects.filter(is_active=True).count(),
            "graduates": site.alumni_count,
        },
    }
    return render(request, "core/about.html", context)


@require_http_methods(["GET", "POST"])
def contact(request):
    if request.method == "POST":
        last_submitted = request.session.get("last_contact_at", 0)
        now = timezone.now().timestamp()
        if now - last_submitted < 20:
            messages.warning(
                request, "Please wait a moment before sending another message."
            )
            return redirect("core:contact")
        form = ContactForm(request.POST)
        if form.is_valid():
            contact_message = form.save()
            request.session["last_contact_at"] = now
            site = SiteSettings.load()
            send_mail(
                subject=f"New EduConnect website message: {contact_message.subject}",
                message=(
                    f"From: {contact_message.name} <{contact_message.email}>\n"
                    f"Phone: {contact_message.phone or 'Not provided'}\n\n"
                    f"{contact_message.message}"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[site.email],
                fail_silently=True,
            )
            messages.success(
                request,
                "Thank you for reaching out. Our team will get back to you within one working day.",
            )
            return redirect("core:contact")
        messages.error(request, "Please check the highlighted fields and try again.")
    else:
        form = ContactForm()
    return render(
        request,
        "core/contact.html",
        {
            "page_title": "Contact us",
            "body_class": "page-contact",
            "form": form,
            "site": SiteSettings.load(),
        },
    )


def error_404(request, exception):
    return render(
        request,
        "404.html",
        {"page_title": "Page not found"},
        status=404,
    )


def error_500(request):
    return render(
        request,
        "500.html",
        {"page_title": "Something went wrong"},
        status=500,
    )
