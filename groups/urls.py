from django.urls import path

from . import views

app_name = "groups"

urlpatterns = [
    path("groups/", views.index, name="index"),
    path("groups/new/", views.create, name="create"),
    path("groups/<int:pk>/", views.detail, name="detail"),
    path("groups/<int:pk>/grid/", views.grid, name="grid"),
    path("groups/<int:pk>/invite/", views.invite, name="invite"),
    path("groups/invites/<int:pk>/accept/", views.accept_invite, name="accept_invite"),
    path("groups/invites/<int:pk>/decline/", views.decline_invite, name="decline_invite"),
    path("groups/<int:pk>/leave/", views.leave, name="leave"),
    path("groups/<int:pk>/delete/", views.delete, name="delete"),
    path("groups/<int:pk>/members/<int:user_pk>/remove/", views.remove_member, name="remove_member"),
]
