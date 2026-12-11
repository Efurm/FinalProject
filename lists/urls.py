from django.urls import path, re_path

from catalog.tmdb import TMDB_ID_PATTERN

from . import views

app_name = "lists"

urlpatterns = [
    path("lists/", views.index, name="index"),
    path("lists/new/", views.create, name="create"),
    path("lists/<int:pk>/", views.detail, name="detail"),
    path("lists/<int:pk>/edit/", views.edit, name="edit"),
    path("lists/<int:pk>/delete/", views.delete, name="delete"),
    path("lists/<int:pk>/items/", views.add_item, name="add_item"),
    path("lists/<int:pk>/members/", views.add_member, name="add_member"),
    path("lists/<int:pk>/members/<int:user_pk>/role/", views.change_role, name="change_role"),
    path("lists/<int:pk>/members/<int:user_pk>/remove/", views.remove_member, name="remove_member"),
    path("lists/<int:pk>/leave/", views.leave, name="leave"),
    path("lists/<int:pk>/visibility/", views.visibility, name="visibility"),
    path("lists/<int:pk>/items/<int:item_pk>/remove/", views.remove_item, name="remove_item"),
    path("lists/<int:pk>/items/<int:item_pk>/note/", views.edit_note, name="edit_note"),
    # <media_type> is limited to movie or tv; anything else doesn't match (404).
    re_path(
        rf"^lists/menu/(?P<media_type>movie|tv)/(?P<tmdb_id>{TMDB_ID_PATTERN})/$", views.add_menu, name="add_menu"
    ),
]
