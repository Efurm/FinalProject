"""Test-only URLs: the real project URLs plus one ordinary (unmarked) page.

Used to prove that pages require login by default, before any real
protected page exists.
"""

from django.http import HttpResponse
from django.urls import include, path


def ordinary_page(request):
    return HttpResponse("private content")


urlpatterns = [
    path("", include("config.urls")),
    path("test-protected/", ordinary_page, name="test_protected"),
]
