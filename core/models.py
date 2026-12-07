from django.conf import settings
from django.core.cache import cache
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse


class SiteSettings(models.Model):
    """Singleton-style website configuration editable from Django admin."""

    site_name = models.CharField(max_length=80, default="EduConnect")
    tagline = models.CharField(
        max_length=160,
        default="Learn today. Lead tomorrow.",
        help_text="Short line used in the footer and metadata.",
    )
    short_about = models.TextField(
        default=(
            "EduConnect is a career-focused learning institute helping ambitious "
            "learners build practical, industry-ready skills."
        )
    )
    email = models.EmailField(default="hello@educonnect.in")
    admissions_email = models.EmailField(default="admissions@educonnect.in")
    phone = models.CharField(max_length=30, default="+91 98765 43210")
    phone_secondary = models.CharField(max_length=30, blank=True)
    address = models.CharField(
        max_length=255,
        default="3rd Floor, Knowledge Park, Sector 18, New Delhi 110001",
    )
    office_hours = models.CharField(
        max_length=120, default="Mon – Sat, 9:00 AM – 7:00 PM"
    )
    established_year = models.PositiveIntegerField(default=2012)
    students_trained = models.PositiveIntegerField(
        default=12500,
        help_text="Marketing statistic shown on the homepage.",
    )
    alumni_count = models.PositiveIntegerField(
        default=9800,
        help_text="Successful graduates statistic shown on the homepage.",
    )
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)
    x_url = models.URLField(blank=True, verbose_name="X (Twitter) URL")
    google_maps_url = models.URLField(
        blank=True,
        help_text="Optional link used by the 'Get directions' button.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Website settings"
        verbose_name_plural = "Website settings"

    def __str__(self):
        return "Website settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)
        cache.delete("educonnect_site_settings")

    @classmethod
    def load(cls):
        settings_obj = cache.get("educonnect_site_settings")
        if settings_obj is None:
            settings_obj, _ = cls.objects.get_or_create(
                pk=1,
                defaults={"site_name": getattr(settings, "SITE_NAME", "EduConnect")},
            )
            cache.set("educonnect_site_settings", settings_obj, 300)
        return settings_obj


class Testimonial(models.Model):
    student_name = models.CharField(max_length=100)
    role = models.CharField(
        max_length=140,
        blank=True,
        help_text="e.g. Software Engineer at TechNova",
    )
    course = models.ForeignKey(
        "courses.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="testimonials",
    )
    quote = models.TextField()
    rating = models.PositiveSmallIntegerField(
        default=5, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    photo = models.ImageField(upload_to="testimonials/", blank=True)
    is_published = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name_plural = "Testimonials"

    def __str__(self):
        return f"{self.student_name} — {self.rating}/5"

    @property
    def initials(self):
        parts = self.student_name.split()
        return "".join(part[0] for part in parts[:2]).upper()


class ContactMessage(models.Model):
    STATUS_NEW = "new"
    STATUS_READ = "read"
    STATUS_REPLIED = "replied"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_NEW, "New"),
        (STATUS_READ, "Read"),
        (STATUS_REPLIED, "Replied"),
        (STATUS_CLOSED, "Closed"),
    ]

    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    subject = models.CharField(max_length=160)
    message = models.TextField()
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_NEW, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "contact message"
        verbose_name_plural = "contact messages"

    def __str__(self):
        return f"{self.name} — {self.subject}"
