from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from core.models import SiteSettings
from courses.models import Course

from .forms import AdmissionEnquiryForm
from .models import AdmissionEnquiry


@require_http_methods(["GET", "POST"])
def enquiry(request):
    profile = getattr(request.user, "profile", None) if request.user.is_authenticated else None
    initial = {}
    if request.user.is_authenticated:
        initial = {
            "full_name": request.user.get_full_name(),
            "email": request.user.email,
            "phone": profile.phone if profile else "",
            "qualification": profile.qualification if profile else "",
        }

    requested_course = None
    course_slug = request.GET.get("course")
    if course_slug:
        requested_course = Course.objects.filter(
            slug=course_slug, is_active=True
        ).first()
        if requested_course:
            initial["course"] = requested_course
    elif profile and profile.interested_course_id:
        requested_course = profile.interested_course
        initial["course"] = requested_course

    if request.method == "POST":
        last_enquiry = request.session.get("last_enquiry_at", 0)
        now = timezone.now().timestamp()
        if now - last_enquiry < settings.ENQUIRY_COOLDOWN_SECONDS:
            messages.warning(
                request,
                "Your previous enquiry was just submitted. Please wait a moment before trying again.",
            )
            return redirect("admissions:enquiry")

        form = AdmissionEnquiryForm(request.POST)
        if form.is_valid():
            enquiry_obj = form.save(commit=False)
            enquiry_obj.source_page = request.META.get("HTTP_REFERER", "")[:255]
            enquiry_obj.save()
            request.session["last_enquiry_at"] = now
            request.session["last_enquiry_ref"] = enquiry_obj.reference

            site = SiteSettings.load()
            send_mail(
                subject=f"New admission enquiry {enquiry_obj.reference}",
                message=(
                    f"Reference: {enquiry_obj.reference}\n"
                    f"Student: {enquiry_obj.full_name}\n"
                    f"Email: {enquiry_obj.email}\n"
                    f"Phone: {enquiry_obj.phone}\n"
                    f"Course: {enquiry_obj.course or 'Not selected'}\n"
                    f"Qualification: {enquiry_obj.get_qualification_display()}\n\n"
                    f"Message:\n{enquiry_obj.message or '—'}"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[site.admissions_email],
                fail_silently=True,
            )
            messages.success(
                request,
                "Your enquiry has been received. Our admissions team will contact you shortly.",
            )
            return redirect(
                f"{reverse('admissions:success')}?ref={enquiry_obj.reference}"
            )
        messages.error(request, "Please review the highlighted fields and try again.")
    else:
        form = AdmissionEnquiryForm(initial=initial)

    return render(
        request,
        "admissions/enquiry.html",
        {
            "page_title": "Admission enquiry",
            "body_class": "page-enquiry",
            "form": form,
            "requested_course": requested_course,
        },
    )


@require_http_methods(["GET"])
def enquiry_success(request):
    reference = request.GET.get("ref") or request.session.get("last_enquiry_ref")
    enquiry_obj = None
    if reference:
        enquiry_obj = AdmissionEnquiry.objects.filter(reference=reference).first()
    return render(
        request,
        "admissions/enquiry_success.html",
        {
            "page_title": "Enquiry received",
            "body_class": "page-enquiry-success",
            "enquiry": enquiry_obj,
        },
    )
