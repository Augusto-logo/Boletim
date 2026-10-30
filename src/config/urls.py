from django.contrib import admin
from django.views.generic.base import RedirectView
from django.urls import path

from config.views import health


urlpatterns = [
    path("", RedirectView.as_view(url="/admin/"), name="home"),
    path("admin/", admin.site.urls),
    path("health/", health, name="health"),
]
