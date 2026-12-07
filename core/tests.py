from django.contrib.auth.models import AnonymousUser
from django.core import mail
from django.core.cache import cache
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from courses.models import Course, CourseCategory
from faculty.models import Faculty

from .models import ContactMessage, SiteSettings, Testimonial
from .views import error_500


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class PublicPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = CourseCategory.objects.create(name="Technology", slug="technology")
        instructor = Faculty.objects.create(
            name="Priya Sharma",
            slug="priya-sharma",
            designation="Mentor",
            qualification="M.Tech",
            specialization="Python, Django",
            bio="Experienced mentor.",
        )
        cls.course = Course.objects.create(
            category=category,
            instructor=instructor,
            code="EC-T101",
            title="Python Programming",
            slug="python-programming",
            short_description="Learn Python from scratch.",
            description="A practical Python course.",
            duration="6 months",
            fee=45000,
            level=Course.LEVEL_BEGINNER,
        )
        Testimonial.objects.create(
            student_name="Aarav Sharma",
            quote="A great learning experience.",
            rating=5,
        )
        SiteSettings.objects.create(pk=1)

    def setUp(self):
        cache.clear()

    def test_home_page_renders(self):
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python Programming")
        self.assertContains(response, SiteSettings.load().site_name)

    def test_about_page_renders(self):
        response = self.client.get(reverse("core:about"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Priya Sharma")

    def test_contact_page_renders(self):
        response = self.client.get(reverse("core:contact"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="website"')

    def test_contact_submission_creates_message_and_sends_email(self):
        response = self.client.post(
            reverse("core:contact"),
            {
                "name": "Meera Nair",
                "email": "meera@example.com",
                "phone": "+91 98765 43210",
                "subject": "Course details",
                "message": "I would like to know more about the Python course.",
                "website": "",
            },
            follow=True,
        )
        self.assertRedirects(response, reverse("core:contact"))
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertContains(response, "Thank you for reaching out")

    def test_contact_honeypot_blocks_submission(self):
        response = self.client.post(
            reverse("core:contact"),
            {
                "name": "Spam Bot",
                "email": "bot@example.com",
                "subject": "Buy now",
                "message": "This message is definitely long enough to pass.",
                "website": "https://spam.example.com",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
        self.assertIn("website", response.context["form"].errors)

    def test_contact_cooldown_blocks_rapid_resubmission(self):
        payload = {
            "name": "Meera Nair",
            "email": "meera@example.com",
            "subject": "Course details",
            "message": "I would like to know more about the Python course.",
            "website": "",
        }
        self.client.post(reverse("core:contact"), payload)
        response = self.client.post(reverse("core:contact"), payload, follow=True)
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertContains(response, "wait a moment")

    def test_contact_requires_csrf_token(self):
        client = self.client_class(enforce_csrf_checks=True)
        response = client.post(
            reverse("core:contact"),
            {
                "name": "No CSRF",
                "email": "nocsrf@example.com",
                "subject": "Hello",
                "message": "This should be rejected by CSRF protection.",
            },
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_site_settings_is_a_singleton(self):
        settings_obj = SiteSettings.load()
        settings_obj.site_name = "Other"
        settings_obj.save()
        self.assertEqual(settings_obj.pk, 1)
        self.assertEqual(SiteSettings.objects.count(), 1)
        self.assertEqual(SiteSettings.objects.get(pk=1).site_name, "Other")

    def test_custom_404_page(self):
        response = self.client.get("/this-page-does-not-exist/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Page not found", status_code=404)

    def test_custom_500_page(self):
        request = RequestFactory().get("/boom/")
        request.user = AnonymousUser()
        response = error_500(request)
        self.assertEqual(response.status_code, 500)
        self.assertIn("Something went wrong", response.content.decode())
