from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import SiteSettings
from courses.models import Course, CourseCategory

from .models import AdmissionEnquiry


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class AdmissionEnquiryTests(TestCase):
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

    def payload(self, **overrides):
        data = {
            "full_name": "Aarav Sharma",
            "email": "aarav@example.com",
            "phone": "+91 98765 43210",
            "course": self.course.pk,
            "qualification": "bachelors",
            "message": "I would like to join the next cohort.",
            "consent": "on",
            "website": "",
        }
        data.update(overrides)
        return data

    def test_enquiry_page_renders(self):
        response = self.client.get(reverse("admissions:enquiry"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python Programming")

    def test_course_query_param_preselects_course(self):
        response = self.client.get(
            reverse("admissions:enquiry"), {"course": self.course.slug}
        )
        self.assertEqual(response.context["requested_course"], self.course)

    def test_valid_enquiry_creates_record_with_reference_and_emails(self):
        response = self.client.post(
            reverse("admissions:enquiry"), self.payload(), follow=True
        )
        enquiry = AdmissionEnquiry.objects.get()
        self.assertRegex(enquiry.reference, r"^EC-[A-F0-9]{8}$")
        self.assertEqual(enquiry.status, AdmissionEnquiry.STATUS_NEW)
        self.assertEqual(len(mail.outbox), 1)
        self.assertRedirects(
            response, f"{reverse('admissions:success')}?ref={enquiry.reference}"
        )
        self.assertContains(response, enquiry.reference)

    def test_honeypot_rejects_bot_submission(self):
        response = self.client.post(
            reverse("admissions:enquiry"),
            self.payload(website="https://spam.example.com"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(AdmissionEnquiry.objects.count(), 0)
        self.assertIn("website", response.context["form"].errors)

    def test_missing_consent_is_rejected(self):
        response = self.client.post(
            reverse("admissions:enquiry"), self.payload(consent="")
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(AdmissionEnquiry.objects.count(), 0)
        self.assertContains(response, "provide consent")

    def test_invalid_phone_is_rejected(self):
        response = self.client.post(
            reverse("admissions:enquiry"), self.payload(phone="abc")
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(AdmissionEnquiry.objects.count(), 0)

    def test_session_cooldown_blocks_rapid_duplicate(self):
        self.client.post(reverse("admissions:enquiry"), self.payload())
        response = self.client.post(
            reverse("admissions:enquiry"),
            self.payload(email="second@example.com"),
            follow=True,
        )
        self.assertEqual(AdmissionEnquiry.objects.count(), 1)
        self.assertContains(response, "wait a moment")

    def test_requires_csrf_token(self):
        client = self.client_class(enforce_csrf_checks=True)
        response = client.post(reverse("admissions:enquiry"), self.payload())
        self.assertEqual(response.status_code, 403)
        self.assertEqual(AdmissionEnquiry.objects.count(), 0)

    def test_success_page_works_without_reference(self):
        response = self.client.get(reverse("admissions:success"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enquiry")


class AdmissionAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.admin = User.objects.create_superuser(
            username="admin@example.com",
            email="admin@example.com",
            password="AdminPass!234",
        )
        cls.enquiry = AdmissionEnquiry.objects.create(
            full_name="Aarav Sharma",
            email="aarav@example.com",
            phone="+91 98765 43210",
            qualification="bachelors",
            message="Please share the next cohort details.",
            consent=True,
        )

    def setUp(self):
        cache.clear()
        self.client.force_login(self.admin)

    def changelist_url(self):
        return reverse("admin:admissions_admissionenquiry_changelist")

    def test_admin_changelist_loads(self):
        response = self.client.get(self.changelist_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.enquiry.reference)

    def test_mark_contacted_action(self):
        response = self.client.post(
            self.changelist_url(),
            {
                "action": "mark_contacted",
                "_selected_action": [self.enquiry.pk],
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.enquiry.refresh_from_db()
        self.assertEqual(self.enquiry.status, AdmissionEnquiry.STATUS_CONTACTED)

    def test_export_as_csv_action(self):
        response = self.client.post(
            self.changelist_url(),
            {
                "action": "export_as_csv",
                "_selected_action": [self.enquiry.pk],
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        content = response.content.decode()
        self.assertIn("Reference,Name,Email", content)
        self.assertIn(self.enquiry.reference, content)
        self.assertIn("Aarav Sharma", content)
