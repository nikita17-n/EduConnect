from django.contrib import admin
from django.utils.html import format_html
from django.utils.text import slugify

from .models import Course, CourseCategory, CourseModule, LearningOutcome


class CourseModuleInline(admin.StackedInline):
    model = CourseModule
    extra = 1
    fields = ("title", "duration", "topics", "order")
    ordering = ("order",)


class LearningOutcomeInline(admin.TabularInline):
    model = LearningOutcome
    extra = 2
    fields = ("text", "order")
    ordering = ("order",)


@admin.register(CourseCategory)
class CourseCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon", "course_total", "order", "is_active")
    list_editable = ("order", "is_active")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}

    @admin.display(description="Courses")
    def course_total(self, obj):
        return obj.courses.count()


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "code",
        "category",
        "instructor",
        "level",
        "fee",
        "duration",
        "is_featured",
        "is_active",
    )
    list_filter = (
        "category",
        "level",
        "mode",
        "is_featured",
        "is_active",
        "start_date",
    )
    search_fields = ("title", "code", "short_description", "instructor__name")
    prepopulated_fields = {"slug": ("title",)}
    list_editable = ("is_featured", "is_active")
    list_per_page = 20
    inlines = [CourseModuleInline, LearningOutcomeInline]
    readonly_fields = ("image_preview", "created_at", "updated_at")
    autocomplete_fields = ("instructor",)
    fieldsets = (
        (
            "Course identity",
            {
                "fields": (
                    "title",
                    "slug",
                    "code",
                    "category",
                    "instructor",
                    "level",
                    "mode",
                )
            },
        ),
        (
            "Description & media",
            {
                "fields": (
                    "short_description",
                    "description",
                    "image",
                    "image_preview",
                )
            },
        ),
        (
            "Fees & schedule",
            {
                "fields": (
                    "fee",
                    "duration",
                    "start_date",
                    "seats_available",
                    "certification",
                )
            },
        ),
        (
            "Visibility",
            {"fields": ("is_featured", "is_active", "created_at", "updated_at")},
        ),
    )

    def save_model(self, request, obj, form, change):
        if not obj.slug:
            obj.slug = slugify(obj.title)
        super().save_model(request, obj, form, change)

    @admin.display(description="Image")
    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" alt="{}" style="max-height:120px;border-radius:12px;" />',
                obj.image.url,
                obj.title,
            )
        return "No image uploaded"
