from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("accounts.urls")),
    path("", include("catalog.urls")),
    path("", include("tracking.urls")),
    path("", include("friends.urls")),
    path("", include("groups.urls")),
    path("", include("lists.urls")),
    path("", include("core.urls")),
]
