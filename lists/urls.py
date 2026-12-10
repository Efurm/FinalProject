from django.urls import path, re_path

from . import views

app_name = "lists"

urlpatterns = [
    path("lists/", views.index, name="index"),
    path("lists/new/", views.create, name="create"),
    path("lists/<int:pk>/", views.detail, name="detail"),
    path("lists/<int:pk>/edit/", views.edit, name="edit"),
    path("lists/<int:pk>/delete/", views.delete, name="delete"),
    path("lists/<int:pk>/items/", views.add_item, name="add_item"),
    path("lists/<int:pk>/items/<int:item_pk>/remove/", views.remove_item, name="remove_item"),
    # <media_type> is limited to movie or tv; anything else doesn't match (404).
    re_path(r"^lists/menu/(?P<media_type>movie|tv)/(?P<tmdb_id>[0-9]+)/$", views.add_menu, name="add_menu"),
]
