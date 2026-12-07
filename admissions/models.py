import uuid

from django.db import models


class AdmissionEnquiry(models.Model):
    QUALIFICATION_CHOICES = [
        ("high-school", "High school / 12th"),
        ("bachelors", "Bachelor's degree"),
        ("masters", "Master's degree"),
        ("professional", "Working professional"),
        ("other", "Other"),
    ]

    STATUS_NEW = "new"
    STATUS_CONTACTED = "contacted"
    STATUS_ENROLLED = "enrolled"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_NEW, "New"),
        (STATUS_CONTACTED, "Contacted"),
        (STATUS_ENROLLED, "Enrolled"),
        (STATUS_CLOSED, "Closed"),
    ]

    reference = models.CharField(max_length=16, unique=True, editable=False)
    full_name = models.CharField(max_length=120)
    email = models.EmailField(db_index=True)
    phone = models.CharField(max_length=30)
    course = models.ForeignKey(
        "courses.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="enquiries",
    )
    qualification = models.CharField(
        max_length=40, choices=QUALIFICATION_CHOICES
    )
    message = models.TextField(blank=True)
    consent = models.BooleanField(
        default=False,
        help_text="The enquirer agreed to be contacted about their enquiry.",
    )
    source_page = models.CharField(max_length=255, blank=True)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_NEW, db_index=True
    )
    internal_notes = models.TextField(
        blank=True, help_text="Private notes visible only in the admin panel."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "admission enquiry"
        verbose_name_plural = "admission enquiries"

    def __str__(self):
        return f"{self.reference} · {self.full_name}"

    def save(self, *args, **kwargs):
        if not self.reference:
            for _ in range(10):
                candidate = f"EC-{uuid.uuid4().hex[:8].upper()}"
                if not AdmissionEnquiry.objects.filter(reference=candidate).exists():
                    self.reference = candidate
                    break
        super().save(*args, **kwargs)
