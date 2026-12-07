from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class CourseCategory(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)
    description = models.CharField(max_length=220, blank=True)
    icon = models.CharField(
        max_length=50,
        default="book-open",
        help_text="Lucide icon name, e.g. code-2, chart-no-axes-combined, palette.",
    )
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "course category"
        verbose_name_plural = "course categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def active_course_count(self):
        return self.courses.filter(is_active=True).count()


class Course(models.Model):
    LEVEL_BEGINNER = "beginner"
    LEVEL_INTERMEDIATE = "intermediate"
    LEVEL_ADVANCED = "advanced"
    LEVEL_CHOICES = [
        (LEVEL_BEGINNER, "Beginner"),
        (LEVEL_INTERMEDIATE, "Intermediate"),
        (LEVEL_ADVANCED, "Advanced"),
    ]

    MODE_ON_CAMPUS = "on-campus"
    MODE_ONLINE = "online"
    MODE_HYBRID = "hybrid"
    MODE_CHOICES = [
        (MODE_ON_CAMPUS, "On campus"),
        (MODE_ONLINE, "Online"),
        (MODE_HYBRID, "Hybrid"),
    ]

    category = models.ForeignKey(
        CourseCategory, on_delete=models.PROTECT, related_name="courses"
    )
    instructor = models.ForeignKey(
        "faculty.Faculty",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="courses",
    )
    code = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=140)
    slug = models.SlugField(max_length=160, unique=True)
    short_description = models.CharField(max_length=260)
    description = models.TextField()
    duration = models.CharField(
        max_length=60, help_text="e.g. 6 months · 2 classes per week"
    )
    fee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Course fee in INR.",
    )
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, db_index=True)
    mode = models.CharField(
        max_length=20, choices=MODE_CHOICES, default=MODE_HYBRID
    )
    image = models.ImageField(upload_to="courses/", blank=True)
    certification = models.CharField(
        max_length=160,
        default="Industry-recognised EduConnect certificate",
    )
    start_date = models.DateField(null=True, blank=True)
    seats_available = models.PositiveSmallIntegerField(default=30)
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_featured", "title"]
        verbose_name = "course"
        verbose_name_plural = "courses"

    def __str__(self):
        return f"{self.title} ({self.code})"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("courses:detail", kwargs={"slug": self.slug})

    @property
    def level_label(self):
        return self.get_level_display()


class CourseModule(models.Model):
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="modules"
    )
    title = models.CharField(max_length=140)
    duration = models.CharField(max_length=60, blank=True)
    topics = models.TextField(
        help_text="Enter one topic per line. They are displayed as a checklist."
    )
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "syllabus module"
        verbose_name_plural = "syllabus modules"

    def __str__(self):
        return f"{self.course.code} · {self.title}"

    @property
    def topic_list(self):
        return [line.strip() for line in self.topics.splitlines() if line.strip()]


class LearningOutcome(models.Model):
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="outcomes"
    )
    text = models.CharField(max_length=240)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "learning outcome"
        verbose_name_plural = "learning outcomes"

    def __str__(self):
        return self.text
