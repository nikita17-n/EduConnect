from django.test import TestCase
from django.urls import reverse

from faculty.models import Faculty

from .models import Course, CourseCategory, CourseModule, LearningOutcome


class CoursePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.technology = CourseCategory.objects.create(
            name="Technology", slug="technology", order=1
        )
        cls.design = CourseCategory.objects.create(name="Design", slug="design", order=2)
        cls.instructor = Faculty.objects.create(
            name="Rahul Verma",
            slug="rahul-verma",
            designation="Lead Engineer",
            qualification="B.Tech",
            specialization="Web, Python",
            bio="Mentor bio.",
        )
        cls.python = Course.objects.create(
            category=cls.technology,
            instructor=cls.instructor,
            code="EC-PY101",
            title="Python Programming",
            slug="python-programming",
            short_description="Learn Python from scratch.",
            description="A practical Python course for beginners.",
            duration="6 months",
            fee=45000,
            level=Course.LEVEL_BEGINNER,
            mode=Course.MODE_HYBRID,
            is_featured=True,
        )
        cls.ux = Course.objects.create(
            category=cls.design,
            instructor=cls.instructor,
            code="EC-UX101",
            title="UI/UX Product Design",
            slug="ui-ux-product-design",
            short_description="Design digital products.",
            description="A design course.",
            duration="4 months",
            fee=65000,
            level=Course.LEVEL_INTERMEDIATE,
            mode=Course.MODE_ONLINE,
        )
        cls.hidden = Course.objects.create(
            category=cls.technology,
            code="EC-HID101",
            title="Hidden Course",
            slug="hidden-course",
            short_description="Not visible.",
            description="Hidden.",
            duration="1 month",
            fee=1000,
            level=Course.LEVEL_BEGINNER,
            is_active=False,
        )
        CourseModule.objects.create(
            course=cls.python,
            title="Getting started",
            topics="Install Python\nRun your first script",
        )
        LearningOutcome.objects.create(
            course=cls.python, text="Write clean Python programs"
        )

    def test_course_list_shows_only_active_courses(self):
        response = self.client.get(reverse("courses:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python Programming")
        self.assertContains(response, "UI/UX Product Design")
        self.assertNotContains(response, "Hidden Course")

    def test_search_filters_results(self):
        response = self.client.get(reverse("courses:list"), {"q": "python"})
        self.assertContains(response, "Python Programming")
        self.assertNotContains(response, "UI/UX Product Design")

    def test_category_filter(self):
        response = self.client.get(reverse("courses:list"), {"category": "design"})
        self.assertContains(response, "UI/UX Product Design")
        self.assertNotContains(response, "Python Programming")

    def test_level_and_mode_filter(self):
        response = self.client.get(
            reverse("courses:list"),
            {"level": Course.LEVEL_INTERMEDIATE, "mode": Course.MODE_ONLINE},
        )
        self.assertContains(response, "UI/UX Product Design")
        self.assertNotContains(response, "Python Programming")

    def test_fee_sorting(self):
        response = self.client.get(reverse("courses:list"), {"sort": "fee_low"})
        courses = list(response.context["courses"])
        self.assertEqual([c.slug for c in courses], ["python-programming", "ui-ux-product-design"])

    def test_course_detail_renders_modules_and_outcomes(self):
        response = self.client.get(
            reverse("courses:detail", kwargs={"slug": self.python.slug})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Getting started")
        self.assertContains(response, "Write clean Python programs")
        self.assertContains(response, "Rahul Verma")
        self.assertContains(response, "Enquire")

    def test_inactive_course_returns_404(self):
        response = self.client.get(
            reverse("courses:detail", kwargs={"slug": self.hidden.slug})
        )
        self.assertEqual(response.status_code, 404)
