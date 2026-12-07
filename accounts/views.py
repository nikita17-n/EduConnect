from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.db.models import Case, When
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST

from admissions.models import AdmissionEnquiry
from core.models import SiteSettings
from courses.models import Course

from .forms import LoginForm, ProfileForm, RegistrationForm, StyledPasswordChangeForm
from .models import StudentProfile


def register(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            authenticated_user = authenticate(
                request,
                username=user.username,
                password=form.cleaned_data["password1"],
            )
            if authenticated_user:
                login(request, authenticated_user)
                messages.success(
                    request,
                    f"Welcome to EduConnect, {user.first_name}! Your student account is ready.",
                )
                return redirect("accounts:dashboard")
            messages.success(
                request, "Your account was created. Please sign in to continue."
            )
            return redirect("accounts:login")
        messages.error(request, "Please correct the highlighted fields.")
    else:
        form = RegistrationForm()

    return render(
        request,
        "accounts/register.html",
        {
            "page_title": "Create your student account",
            "body_class": "page-auth",
            "form": form,
        },
    )


class StudentLoginView(LoginView):
    form_class = LoginForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            {
                "page_title": "Student sign in",
                "body_class": "page-auth",
                # LoginView injects a RequestSite as ``site``; restore our configured
                # SiteSettings object for the shared header/footer templates.
                "site": SiteSettings.load(),
            }
        )
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        if not form.cleaned_data.get("remember_me"):
            self.request.session.set_expiry(0)
        messages.success(
            self.request,
            f"Good to see you again, {self.request.user.first_name or 'student'}.",
        )
        return response


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "You have been signed out securely.")
    return redirect("core:home")


@login_required
def dashboard(request):
    profile, _ = StudentProfile.objects.get_or_create(user=request.user)
    selected_course = profile.interested_course
    recommended = Course.objects.filter(is_active=True).exclude(
        pk=selected_course.pk if selected_course else None
    )
    if selected_course:
        recommended = recommended.annotate(
            relevance=Case(
                When(category=selected_course.category, then=0),
                default=1,
            )
        ).order_by("relevance", "-is_featured", "title")
    else:
        recommended = recommended.order_by("-is_featured", "title")

    filled_fields = [
        profile.phone,
        profile.qualification,
        profile.interested_course_id,
        profile.avatar,
        profile.bio,
    ]
    completeness = int(
        (sum(1 for value in filled_fields if value) / len(filled_fields)) * 100
    )

    context = {
        "page_title": "Student dashboard",
        "body_class": "page-dashboard",
        "profile": profile,
        "selected_course": selected_course,
        "recommended_courses": recommended.select_related("category", "instructor")[:3],
        "enquiries": AdmissionEnquiry.objects.filter(
            email__iexact=request.user.email
        ).select_related("course")[:3],
        "completeness": completeness,
        "site": SiteSettings.load(),
    }
    return render(request, "accounts/dashboard.html", context)


@login_required
def profile_edit(request):
    profile, _ = StudentProfile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:dashboard")
        messages.error(request, "Please correct the highlighted fields.")
    else:
        form = ProfileForm(instance=profile)
    return render(
        request,
        "accounts/profile_edit.html",
        {
            "page_title": "Edit profile",
            "body_class": "page-dashboard",
            "form": form,
            "profile": profile,
        },
    )


class StudentPasswordChangeView(PasswordChangeView):
    form_class = StyledPasswordChangeForm
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:dashboard")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile, _ = StudentProfile.objects.get_or_create(user=self.request.user)
        context.update(
            {
                "page_title": "Change password",
                "body_class": "page-dashboard",
                "profile": profile,
            }
        )
        return context

    def form_valid(self, form):
        messages.success(self.request, "Your password has been updated.")
        return super().form_valid(form)
