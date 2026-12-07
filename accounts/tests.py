from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from core.models import SiteSettings
from courses.models import Course, CourseCategory

from .models import StudentProfile

User = get_user_model()


class AccountFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = CourseCategory.objects.create(name="Technology", slug="technology")
        cls.course = Course.objects.create(
            category=category,
            code="EC-PY101",
            title="Python Programming",
            slug="python-programming",
            short_description="Learn Python.",
            description="Python course.",
            duration="6 months",
            fee=45000,
            level=Course.LEVEL_BEGINNER,
        )
        SiteSettings.objects.create(pk=1)

    def setUp(self):
        cache.clear()

    def make_user(self, email="student@example.com", password="Str0ng!Passw0rd"):
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name="Test",
            last_name="Student",
        )
        # A post_save signal creates the StudentProfile automatically.
        StudentProfile.objects.get_or_create(user=user)
        return user

    def register_payload(self, email="newstudent@example.com"):
        return {
            "first_name": "Aarav",
            "last_name": "Sharma",
            "email": email,
            "phone": "+91 98765 43210",
            "qualification": "B.Tech final year",
            "interested_course": self.course.pk,
            "password1": "Str0ng!Passw0rd",
            "password2": "Str0ng!Passw0rd",
            "terms": "on",
        }

    def test_register_creates_user_profile_and_signs_in(self):
        response = self.client.post(
            reverse("accounts:register"), self.register_payload(), follow=True
        )
        self.assertRedirects(response, reverse("accounts:dashboard"))
        user = User.objects.get(email="newstudent@example.com")
        self.assertEqual(user.username, "newstudent@example.com")
        self.assertEqual(user.first_name, "Aarav")
        profile = user.profile
        self.assertEqual(profile.phone, "+91 98765 43210")
        self.assertEqual(profile.interested_course, self.course)
        self.assertTrue(response.context["user"].is_authenticated)

    def test_duplicate_email_registration_is_rejected(self):
        self.make_user(email="taken@example.com")
        response = self.client.post(
            reverse("accounts:register"), self.register_payload("TAKEN@example.com")
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")
        self.assertEqual(User.objects.filter(email__iexact="taken@example.com").count(), 1)

    def test_login_with_email(self):
        self.make_user()
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "student@example.com", "password": "Str0ng!Passw0rd"},
            follow=True,
        )
        self.assertRedirects(response, reverse("accounts:dashboard"))
        self.assertTrue(response.context["user"].is_authenticated)

    def test_login_with_username_still_works(self):
        self.make_user()
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "student@example.com", "password": "Str0ng!Passw0rd"},
        )
        self.assertEqual(response.status_code, 302)

    def test_login_is_case_insensitive_for_email(self):
        self.make_user()
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "STUDENT@EXAMPLE.COM", "password": "Str0ng!Passw0rd"},
        )
        self.assertEqual(response.status_code, 302)

    def test_dashboard_requires_authentication(self):
        response = self.client.get(reverse("accounts:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_dashboard_renders_for_logged_in_student(self):
        self.make_user()
        self.client.login(username="student@example.com", password="Str0ng!Passw0rd")
        response = self.client.get(reverse("accounts:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Welcome back")
        self.assertContains(response, "Python Programming")

    def test_profile_update_updates_user_and_profile(self):
        self.make_user()
        self.client.login(username="student@example.com", password="Str0ng!Passw0rd")
        response = self.client.post(
            reverse("accounts:profile_edit"),
            {
                "first_name": "Updated",
                "last_name": "Name",
                "email": "updated@example.com",
                "phone": "+91 90000 00000",
                "qualification": "M.Com",
                "interested_course": self.course.pk,
                "bio": "Learning data skills.",
                "receive_updates": "on",
            },
            follow=True,
        )
        self.assertRedirects(response, reverse("accounts:dashboard"))
        user = User.objects.get(email="updated@example.com")
        self.assertEqual(user.first_name, "Updated")
        self.assertEqual(user.email, "updated@example.com")
        self.assertEqual(user.username, "updated@example.com")
        self.assertEqual(user.profile.qualification, "M.Com")

    def test_password_change(self):
        self.make_user()
        self.client.login(username="student@example.com", password="Str0ng!Passw0rd")
        response = self.client.post(
            reverse("accounts:password_change"),
            {
                "old_password": "Str0ng!Passw0rd",
                "new_password1": "N3w!Passw0rd",
                "new_password2": "N3w!Passw0rd",
            },
            follow=True,
        )
        self.assertRedirects(response, reverse("accounts:dashboard"))
        self.assertTrue(
            self.client.login(
                username="student@example.com", password="N3w!Passw0rd"
            )
        )

    def test_logout_requires_post(self):
        self.make_user()
        self.client.login(username="student@example.com", password="Str0ng!Passw0rd")
        response = self.client.get(reverse("accounts:logout"))
        self.assertEqual(response.status_code, 405)

    def test_logout_clears_session(self):
        self.make_user()
        self.client.login(username="student@example.com", password="Str0ng!Passw0rd")
        response = self.client.post(reverse("accounts:logout"), follow=True)
        self.assertRedirects(response, reverse("core:home"))
        self.assertFalse(response.context["user"].is_authenticated)

    def test_register_requires_csrf_token(self):
        client = self.client_class(enforce_csrf_checks=True)
        response = client.post(
            reverse("accounts:register"), self.register_payload(), follow=True
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(User.objects.count(), 0)
