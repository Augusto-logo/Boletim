from django.contrib import admin
from django.urls import path

from core.config.views import health

urlpatterns = [
    path("core/admin/", admin.site.urls),
    path("health/", health, name="health"),
]
