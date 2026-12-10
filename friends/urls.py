from django.urls import path

from . import views

app_name = "friends"

urlpatterns = [
    path("friends/", views.index, name="index"),
    path("friends/request/", views.send, name="send"),
    path("friends/requests/<int:pk>/accept/", views.accept, name="accept"),
    path("friends/requests/<int:pk>/decline/", views.decline, name="decline"),
    path("friends/<str:username>/unfriend/", views.unfriend, name="unfriend"),
]
