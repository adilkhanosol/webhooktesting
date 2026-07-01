from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("subjects.api.urls")),
    path("", include("django_prometheus.urls")),
    path("silk/", include("silk.urls", namespace="silk")),
]
