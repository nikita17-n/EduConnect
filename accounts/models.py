from django.conf import settings
from django.db import models


class StudentProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    phone = models.CharField(max_length=30, blank=True)
    qualification = models.CharField(
        max_length=120,
        blank=True,
        help_text="Highest qualification or current study programme.",
    )
    interested_course = models.ForeignKey(
        "courses.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="interested_students",
    )
    avatar = models.ImageField(upload_to="students/avatars/", blank=True)
    bio = models.TextField(blank=True, max_length=500)
    receive_updates = models.BooleanField(
        default=True, help_text="Receive course and admission updates by email."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "student profile"
        verbose_name_plural = "student profiles"

    def __str__(self):
        return self.user.get_full_name() or self.user.email

    @property
    def full_name(self):
        return self.user.get_full_name() or self.user.email.split("@")[0]

    @property
    def initials(self):
        name = self.user.get_full_name()
        if name:
            parts = name.split()
            return "".join(part[0] for part in parts[:2]).upper()
        return self.user.email[:2].upper()

    @property
    def student_id(self):
        return f"EC-{self.user.date_joined.year}-{self.user_id:04d}"
