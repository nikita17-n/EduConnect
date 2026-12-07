from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html

from .models import StudentProfile

User = get_user_model()


class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    can_delete = False
    max_num = 1
    extra = 0
    fields = ("phone", "qualification", "interested_course", "avatar", "bio")
    verbose_name_plural = "Student profile"


class EduConnectUserAdmin(BaseUserAdmin):
    inlines = [StudentProfileInline]
    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "is_staff",
        "is_active",
        "date_joined",
    )
    list_filter = BaseUserAdmin.list_filter + ("profile__interested_course",)
    search_fields = BaseUserAdmin.search_fields + ("profile__phone",)


admin.site.unregister(User)
admin.site.register(User, EduConnectUserAdmin)


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = (
        "student_identity",
        "email",
        "phone",
        "qualification",
        "interested_course",
        "receive_updates",
        "created_at",
    )
    list_filter = ("receive_updates", "interested_course", "created_at")
    search_fields = (
        "user__username",
        "user__email",
        "user__first_name",
        "user__last_name",
        "phone",
        "qualification",
    )
    autocomplete_fields = ("user", "interested_course")
    readonly_fields = ("avatar_preview", "student_id", "created_at", "updated_at")
    list_select_related = ("user", "interested_course")
    date_hierarchy = "created_at"
    fieldsets = (
        (
            "Student account",
            {"fields": ("user", "student_id", "avatar", "avatar_preview")},
        ),
        (
            "Learning profile",
            {
                "fields": (
                    "phone",
                    "qualification",
                    "interested_course",
                    "bio",
                    "receive_updates",
                )
            },
        ),
        ("Record", {"fields": ("created_at", "updated_at")}),
    )

    @admin.display(description="Student", ordering="user__first_name")
    def student_identity(self, obj):
        return obj.user.get_full_name() or obj.user.email

    @admin.display(description="Email", ordering="user__email")
    def email(self, obj):
        return obj.user.email

    @admin.display(description="Student ID")
    def student_id(self, obj):
        return obj.student_id

    @admin.display(description="Avatar")
    def avatar_preview(self, obj):
        if obj.avatar:
            return format_html(
                '<img src="{}" alt="{}" style="width:64px;height:64px;object-fit:cover;border-radius:50%;" />',
                obj.avatar.url,
                obj.full_name,
            )
        return "No avatar uploaded"
