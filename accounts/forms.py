from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    UserCreationForm,
)
from django.db.models import Q

from core.forms import PHONE_VALIDATOR, StyledFormMixin
from courses.models import Course

from .models import StudentProfile

User = get_user_model()


class RegistrationForm(StyledFormMixin, UserCreationForm):
    first_name = forms.CharField(
        max_length=60,
        label="First name",
        widget=forms.TextInput(attrs={"placeholder": "Aarav", "autocomplete": "given-name"}),
    )
    last_name = forms.CharField(
        max_length=60,
        label="Last name",
        widget=forms.TextInput(attrs={"placeholder": "Sharma", "autocomplete": "family-name"}),
    )
    email = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(
            attrs={"placeholder": "you@example.com", "autocomplete": "email"}
        ),
    )
    phone = forms.CharField(
        max_length=30,
        label="Phone number",
        validators=[PHONE_VALIDATOR],
        widget=forms.TextInput(
            attrs={"placeholder": "+91 98765 43210", "autocomplete": "tel"}
        ),
    )
    qualification = forms.CharField(
        max_length=120,
        label="Highest qualification",
        widget=forms.TextInput(
            attrs={"placeholder": "e.g. B.Com graduate, final-year B.Tech student"}
        ),
    )
    interested_course = forms.ModelChoiceField(
        queryset=Course.objects.none(),
        required=False,
        label="Course of interest",
        empty_label="Select a course (optional)",
    )
    terms = forms.BooleanField(
        label="I agree to the Terms of Use and Privacy Policy.",
        error_messages={
            "required": "Please accept the Terms of Use and Privacy Policy to continue."
        },
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["interested_course"].queryset = Course.objects.filter(is_active=True)
        self.fields["password1"].widget.attrs.update(
            {
                "autocomplete": "new-password",
                "placeholder": "Create a strong password",
            }
        )
        self.fields["password2"].widget.attrs.update(
            {
                "autocomplete": "new-password",
                "placeholder": "Repeat your password",
            }
        )
        self.order_fields(
            [
                "first_name",
                "last_name",
                "email",
                "phone",
                "qualification",
                "interested_course",
                "password1",
                "password2",
                "terms",
            ]
        )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if len(email) > 150:
            raise forms.ValidationError("Please use an email address under 150 characters.")
        if User.objects.filter(
            Q(email__iexact=email) | Q(username__iexact=email)
        ).exists():
            raise forms.ValidationError(
                "An account with this email address already exists. Try signing in instead."
            )
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        # The built-in username field is hidden internally and set to the email,
        # so students can sign in with the address they already know.
        user.username = self.cleaned_data["email"]
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        if commit:
            user.save()
            profile, _ = StudentProfile.objects.get_or_create(user=user)
            profile.phone = self.cleaned_data["phone"]
            profile.qualification = self.cleaned_data["qualification"]
            profile.interested_course = self.cleaned_data["interested_course"]
            profile.save()
        return user


class LoginForm(StyledFormMixin, AuthenticationForm):
    username = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(
            attrs={
                "autocomplete": "email",
                "placeholder": "you@example.com",
                "autofocus": True,
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "current-password",
                "placeholder": "Enter your password",
            }
        ),
    )
    remember_me = forms.BooleanField(
        required=False, initial=True, label="Keep me signed in"
    )

    error_messages = {
        "invalid_login": "That email and password do not match our records.",
        "inactive": "This account is inactive. Please contact the EduConnect team.",
    }


class ProfileForm(StyledFormMixin, forms.ModelForm):
    first_name = forms.CharField(max_length=60, label="First name")
    last_name = forms.CharField(max_length=60, label="Last name")
    email = forms.EmailField(label="Email address")

    class Meta:
        model = StudentProfile
        fields = [
            "phone",
            "qualification",
            "interested_course",
            "avatar",
            "bio",
            "receive_updates",
        ]
        widgets = {
            "bio": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Tell us about your learning goals (optional).",
                    "maxlength": 500,
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.instance.user
        self.fields["first_name"].initial = user.first_name
        self.fields["last_name"].initial = user.last_name
        self.fields["email"].initial = user.email
        self.fields["interested_course"].queryset = Course.objects.filter(
            is_active=True
        ) | Course.objects.filter(pk=self.instance.interested_course_id)
        self.order_fields(
            [
                "first_name",
                "last_name",
                "email",
                "phone",
                "qualification",
                "interested_course",
                "avatar",
                "bio",
                "receive_updates",
            ]
        )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if (
            User.objects.filter(
                Q(email__iexact=email) | Q(username__iexact=email)
            )
            .exclude(pk=self.instance.user_id)
            .exists()
        ):
            raise forms.ValidationError("This email address is already in use.")
        return email

    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        user.email = self.cleaned_data["email"]
        user.username = self.cleaned_data["email"]
        if commit:
            user.save()
            profile.save()
        return profile


class StyledPasswordChangeForm(StyledFormMixin, PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("autocomplete", "new-password")
