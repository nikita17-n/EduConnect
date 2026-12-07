import csv

from django.contrib import admin
from django.http import HttpResponse

from .models import AdmissionEnquiry


@admin.register(AdmissionEnquiry)
class AdmissionEnquiryAdmin(admin.ModelAdmin):
    list_display = (
        "reference",
        "full_name",
        "course",
        "phone",
        "qualification",
        "status",
        "created_at",
    )
    list_filter = ("status", "course", "qualification", "created_at")
    search_fields = ("reference", "full_name", "email", "phone", "message")
    date_hierarchy = "created_at"
    readonly_fields = ("reference", "created_at", "updated_at")
    list_per_page = 25
    list_select_related = ("course",)
    actions = ("mark_contacted", "mark_enrolled", "mark_closed", "export_as_csv")
    fieldsets = (
        (
            "Student details",
            {"fields": ("reference", "full_name", "email", "phone", "qualification")},
        ),
        (
            "Enquiry",
            {
                "fields": (
                    "course",
                    "message",
                    "consent",
                    "source_page",
                    "created_at",
                )
            },
        ),
        ("Follow-up", {"fields": ("status", "internal_notes", "updated_at")}),
    )

    @admin.action(description="Mark selected enquiries as contacted")
    def mark_contacted(self, request, queryset):
        updated = queryset.update(status=AdmissionEnquiry.STATUS_CONTACTED)
        self.message_user(request, f"{updated} enquiry(s) marked as contacted.")

    @admin.action(description="Mark selected enquiries as enrolled")
    def mark_enrolled(self, request, queryset):
        updated = queryset.update(status=AdmissionEnquiry.STATUS_ENROLLED)
        self.message_user(request, f"{updated} enquiry(s) marked as enrolled.")

    @admin.action(description="Close selected enquiries")
    def mark_closed(self, request, queryset):
        updated = queryset.update(status=AdmissionEnquiry.STATUS_CLOSED)
        self.message_user(request, f"{updated} enquiry(s) closed.")

    @admin.action(description="Export selected enquiries as CSV")
    def export_as_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="educonnect-enquiries.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "Reference",
                "Name",
                "Email",
                "Phone",
                "Course",
                "Qualification",
                "Status",
                "Created",
                "Message",
            ]
        )
        for enquiry in queryset.select_related("course"):
            writer.writerow(
                [
                    enquiry.reference,
                    enquiry.full_name,
                    enquiry.email,
                    enquiry.phone,
                    enquiry.course.title if enquiry.course else "",
                    enquiry.get_qualification_display(),
                    enquiry.get_status_display(),
                    enquiry.created_at.isoformat(),
                    enquiry.message,
                ]
            )
        return response
