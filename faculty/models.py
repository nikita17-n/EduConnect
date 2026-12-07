from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Faculty(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    designation = models.CharField(max_length=120)
    qualification = models.CharField(max_length=180)
    experience_years = models.PositiveSmallIntegerField(default=5)
    specialization = models.CharField(
        max_length=220,
        help_text="Comma-separated areas of expertise.",
    )
    bio = models.TextField()
    photo = models.ImageField(upload_to="faculty/", blank=True)
    email = models.EmailField(blank=True)
    linkedin_url = models.URLField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "faculty member"
        verbose_name_plural = "faculty"

    def __str__(self):
        return f"{self.name} — {self.designation}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("faculty:detail", kwargs={"slug": self.slug})

    @property
    def initials(self):
        parts = self.name.replace("Dr. ", "").split()
        return "".join(part[0] for part in parts[:2]).upper()

    @property
    def specialization_list(self):
        return [item.strip() for item in self.specialization.split(",") if item.strip()]

    @property
    def first_name(self):
        return self.name.replace("Dr. ", "").split()[0] if self.name else ""
