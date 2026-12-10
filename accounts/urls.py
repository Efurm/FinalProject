from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("signup/", views.signup, name="signup"),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    # LogoutView only accepts POST (GET logout was removed in Django 5.0).
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
]
