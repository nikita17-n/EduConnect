from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "EduConnect Administration"
admin.site.site_title = "EduConnect Admin"
admin.site.index_title = "Institute overview"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("courses/", include("courses.urls")),
    path("faculty/", include("faculty.urls")),
    path("admissions/", include("admissions.urls")),
    path("accounts/", include("accounts.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = "core.views.error_404"
handler500 = "core.views.error_500"
