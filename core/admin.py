from django.contrib import admin
from django.utils.html import format_html

from .models import ContactMessage, SiteSettings, Testimonial


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        (
            "Brand",
            {"fields": ("site_name", "tagline", "short_about", "established_year")},
        ),
        (
            "Contact details",
            {
                "fields": (
                    "email",
                    "admissions_email",
                    "phone",
                    "phone_secondary",
                    "address",
                    "office_hours",
                    "google_maps_url",
                )
            },
        ),
        (
            "Homepage statistics",
            {
                "fields": ("students_trained", "alumni_count"),
                "description": "These values appear in the homepage and about statistics.",
            },
        ),
        (
            "Social links",
            {
                "fields": (
                    "facebook_url",
                    "instagram_url",
                    "linkedin_url",
                    "youtube_url",
                    "x_url",
                )
            },
        ),
    )
    readonly_fields = ("updated_at",)

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = (
        "student_name",
        "role",
        "course",
        "rating",
        "is_featured",
        "is_published",
        "order",
    )
    list_editable = ("is_featured", "is_published", "order")
    list_filter = ("is_published", "is_featured", "rating", "course__category")
    search_fields = ("student_name", "role", "quote", "course__title")
    list_per_page = 25
    fieldsets = (
        ("Student", {"fields": ("student_name", "role", "course", "photo")}),
        ("Testimonial", {"fields": ("quote", "rating")}),
        ("Visibility", {"fields": ("is_published", "is_featured", "order")}),
    )


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "subject", "email", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("name", "email", "subject", "message")
    date_hierarchy = "created_at"
    readonly_fields = ("name", "email", "phone", "subject", "message", "created_at", "updated_at")
    list_per_page = 25
    actions = ("mark_as_read", "mark_as_replied", "mark_as_closed")

    fieldsets = (
        (
            "Message",
            {
                "fields": (
                    "name",
                    "email",
                    "phone",
                    "subject",
                    "message",
                    "created_at",
                )
            },
        ),
        ("Follow-up", {"fields": ("status", "updated_at")}),
    )

    @admin.action(description="Mark selected messages as read")
    def mark_as_read(self, request, queryset):
        updated = queryset.update(status=ContactMessage.STATUS_READ)
        self.message_user(request, f"{updated} message(s) marked as read.")

    @admin.action(description="Mark selected messages as replied")
    def mark_as_replied(self, request, queryset):
        updated = queryset.update(status=ContactMessage.STATUS_REPLIED)
        self.message_user(request, f"{updated} message(s) marked as replied.")

    @admin.action(description="Close selected messages")
    def mark_as_closed(self, request, queryset):
        updated = queryset.update(status=ContactMessage.STATUS_CLOSED)
        self.message_user(request, f"{updated} message(s) closed.")
