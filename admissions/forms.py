from django import forms

from core.forms import PHONE_VALIDATOR, HoneypotMixin, StyledFormMixin
from courses.models import Course

from .models import AdmissionEnquiry

QUALIFICATION_CHOICES = [
    ("", "Select your highest qualification"),
    *AdmissionEnquiry.QUALIFICATION_CHOICES,
]


class AdmissionEnquiryForm(StyledFormMixin, HoneypotMixin, forms.ModelForm):
    website = forms.CharField(required=False, label="")
    qualification = forms.ChoiceField(choices=QUALIFICATION_CHOICES)
    course = forms.ModelChoiceField(
        queryset=Course.objects.none(),
        label="Interested course",
        empty_label="Select a programme",
    )
    phone = forms.CharField(
        max_length=30,
        validators=[PHONE_VALIDATOR],
        widget=forms.TextInput(
            attrs={"placeholder": "+91 98765 43210", "autocomplete": "tel"}
        ),
    )
    consent = forms.BooleanField(
        label="I agree to be contacted by the EduConnect admissions team.",
        error_messages={
            "required": "Please provide consent so our team can respond to your enquiry."
        },
    )

    class Meta:
        model = AdmissionEnquiry
        fields = [
            "full_name",
            "email",
            "phone",
            "course",
            "qualification",
            "message",
            "consent",
        ]
        widgets = {
            "full_name": forms.TextInput(
                attrs={"placeholder": "Your full name", "autocomplete": "name"}
            ),
            "email": forms.EmailInput(
                attrs={"placeholder": "you@example.com", "autocomplete": "email"}
            ),
            "message": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Tell us about your goals or any questions (optional).",
                }
            ),
        }
        labels = {"full_name": "Student name"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["course"].queryset = Course.objects.filter(is_active=True)

    def clean_full_name(self):
        name = self.cleaned_data["full_name"].strip()
        if len(name) < 2:
            raise forms.ValidationError("Please enter the student's full name.")
        return name

    def clean_message(self):
        message = self.cleaned_data.get("message", "").strip()
        if message and len(message) < 10:
            raise forms.ValidationError("Please add a little more detail.")
        return message
