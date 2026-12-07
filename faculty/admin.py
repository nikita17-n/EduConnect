from django.contrib import admin
from django.utils.html import format_html

from .models import Faculty


@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "designation",
        "specialization",
        "experience_years",
        "photo_preview",
        "is_active",
        "order",
    )
    list_filter = ("is_active", "experience_years")
    search_fields = ("name", "designation", "qualification", "specialization", "bio")
    prepopulated_fields = {"slug": ("name",)}
    list_editable = ("is_active", "order")
    readonly_fields = ("photo_preview", "created_at", "updated_at")
    fieldsets = (
        (
            "Profile",
            {
                "fields": (
                    "name",
                    "slug",
                    "designation",
                    "qualification",
                    "experience_years",
                    "specialization",
                )
            },
        ),
        ("Biography", {"fields": ("bio",)}),
        ("Photo & contact", {"fields": ("photo", "photo_preview", "email", "linkedin_url")}),
        ("Visibility", {"fields": ("is_active", "order", "created_at", "updated_at")}),
    )

    @admin.display(description="Photo")
    def photo_preview(self, obj):
        if obj.photo:
            return format_html(
                '<img src="{}" alt="{}" style="width:56px;height:56px;object-fit:cover;border-radius:50%;" />',
                obj.photo.url,
                obj.name,
            )
        return "—"
