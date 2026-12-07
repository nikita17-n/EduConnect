from courses.models import CourseCategory

from .models import SiteSettings


def site_settings(request):
    """Expose site-wide settings and navigation data to every template."""
    return {
        "site": SiteSettings.load(),
        "nav_categories": CourseCategory.objects.filter(is_active=True).order_by(
            "order", "name"
        )[:6],
    }
