from django import forms

from core.forms import StyledFormMixin

from .models import Course, CourseCategory


class CourseFilterForm(StyledFormMixin, forms.Form):
    q = forms.CharField(
        required=False,
        label="Search courses",
        widget=forms.TextInput(
            attrs={
                "placeholder": "Search by course, skill or instructor…",
                "aria-label": "Search courses",
            }
        ),
    )
    category = forms.ModelChoiceField(
        queryset=CourseCategory.objects.filter(is_active=True),
        required=False,
        empty_label="All categories",
        label="Category",
        to_field_name="slug",
    )
    level = forms.ChoiceField(
        choices=[("", "All levels")] + Course.LEVEL_CHOICES,
        required=False,
        label="Level",
    )
    mode = forms.ChoiceField(
        choices=[("", "Any study mode")] + Course.MODE_CHOICES,
        required=False,
        label="Study mode",
    )
    sort = forms.ChoiceField(
        choices=[
            ("featured", "Recommended"),
            ("fee_low", "Fee: low to high"),
            ("fee_high", "Fee: high to low"),
            ("newest", "Newest first"),
        ],
        required=False,
        label="Sort by",
    )
