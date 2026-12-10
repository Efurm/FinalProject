from django.urls import path, re_path

from . import views

app_name = "catalog"

urlpatterns = [
    path("search/", views.search, name="search"),
    path("browse/", views.browse, name="browse"),
    # <media_type> is limited to movie or tv; anything else doesn't match (404).
    re_path(r"^title/(?P<media_type>movie|tv)/(?P<tmdb_id>[0-9]+)/$", views.detail, name="detail"),
]
