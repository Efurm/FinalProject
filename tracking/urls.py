from django.urls import path, re_path

from catalog.tmdb import TMDB_ID_PATTERN

from . import views

app_name = "tracking"

# <media_type> is limited to movie or tv; anything else doesn't match (404).
MEDIA = rf"(?P<media_type>movie|tv)/(?P<tmdb_id>{TMDB_ID_PATTERN})"

urlpatterns = [
    path("titles/", views.my_titles, name="my_titles"),
    re_path(rf"^titles/{MEDIA}/status/$", views.set_status, name="set_status"),
    re_path(rf"^titles/{MEDIA}/untrack/$", views.untrack, name="untrack"),
    re_path(rf"^titles/{MEDIA}/rating/$", views.set_rating, name="set_rating"),
]
