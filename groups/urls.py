from django.urls import path

from . import views

app_name = "groups"

urlpatterns = [
    path("groups/", views.index, name="index"),
    path("groups/new/", views.create, name="create"),
    path("groups/<int:pk>/invite/", views.invite, name="invite"),
    path("groups/invites/<int:pk>/accept/", views.accept_invite, name="accept_invite"),
    path("groups/invites/<int:pk>/decline/", views.decline_invite, name="decline_invite"),
]
