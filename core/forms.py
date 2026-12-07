from django import forms
from django.core.validators import RegexValidator

from .models import ContactMessage

PHONE_VALIDATOR = RegexValidator(
    regex=r"^[0-9+\-()\s]{7,20}$",
    message="Enter a valid phone number using digits, spaces, +, - or brackets.",
)


class StyledFormMixin:
    """Apply consistent, accessible field classes and attributes."""

    def _style_fields(self):
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.HiddenInput):
                continue
            existing = widget.attrs.get("class", "")
            if isinstance(widget, forms.CheckboxInput):
                css_class = "form-check-input"
            elif isinstance(widget, forms.Select):
                css_class = "form-select"
            else:
                css_class = "form-control"
            widget.attrs["class"] = f"{existing} {css_class}".strip()
            if isinstance(widget, forms.Textarea) and "rows" not in widget.attrs:
                widget.attrs["rows"] = 5
            if field.required:
                widget.attrs.setdefault("aria-required", "true")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style_fields()


class HoneypotMixin:
    """A simple, accessibility-safe spam trap completed only by bots."""

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("Your submission could not be processed.")
        return ""


class ContactForm(StyledFormMixin, HoneypotMixin, forms.ModelForm):
    website = forms.CharField(required=False, label="")
    phone = forms.CharField(
        required=False,
        validators=[PHONE_VALIDATOR],
        widget=forms.TextInput(attrs={"placeholder": "+91 98765 43210"}),
    )

    class Meta:
        model = ContactMessage
        fields = ["name", "email", "phone", "subject", "message"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Your full name"}),
            "email": forms.EmailInput(attrs={"placeholder": "you@example.com"}),
            "subject": forms.TextInput(
                attrs={"placeholder": "How can our team help?"}
            ),
            "message": forms.Textarea(
                attrs={"placeholder": "Tell us a little about your question…", "rows": 6}
            ),
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if len(name) < 2:
            raise forms.ValidationError("Please enter your full name.")
        return name

    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if len(message) < 15:
            raise forms.ValidationError(
                "Please add a little more detail (at least 15 characters)."
            )
        return message
