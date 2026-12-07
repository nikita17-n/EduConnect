from django.test import TestCase
from django.urls import reverse

from courses.models import Course, CourseCategory

from .models import Faculty


class FacultyPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = CourseCategory.objects.create(name="Technology", slug="technology")
        cls.faculty = Faculty.objects.create(
            name="Dr. Ananya Iyer",
            slug="ananya-iyer",
            designation="Principal Data Scientist",
            qualification="Ph.D. in Computer Science",
            experience_years=12,
            specialization="Machine Learning, Python, Data Science",
            bio="Ananya builds production ML systems and mentors learners.",
        )
        cls.inactive = Faculty.objects.create(
            name="Inactive Mentor",
            slug="inactive-mentor",
            designation="Mentor",
            qualification="M.Sc.",
            specialization="Testing",
            bio="Not visible.",
            is_active=False,
        )
        Course.objects.create(
            category=category,
            instructor=cls.faculty,
            code="EC-DS201",
            title="Data Science",
            slug="data-science",
            short_description="Applied data science.",
            description="Data science course.",
            duration="6 months",
            fee=70000,
            level=Course.LEVEL_INTERMEDIATE,
        )

    def test_faculty_list_shows_active_only(self):
        response = self.client.get(reverse("faculty:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dr. Ananya Iyer")
        self.assertNotContains(response, "Inactive Mentor")

    def test_faculty_detail_renders_profile_and_courses(self):
        response = self.client.get(
            reverse("faculty:detail", kwargs={"slug": self.faculty.slug})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Principal Data Scientist")
        self.assertContains(response, "Machine Learning")
        self.assertContains(response, "Data Science")

    def test_inactive_faculty_returns_404(self):
        response = self.client.get(
            reverse("faculty:detail", kwargs={"slug": self.inactive.slug})
        )
        self.assertEqual(response.status_code, 404)
