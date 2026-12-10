from django.shortcuts import render


def home(request):
    """Public landing page. Becomes the dashboard for logged-in users in Phase 4."""
    return render(request, "core/home.html")


def about(request):
    """Public page explaining Watchparty and crediting TMDB."""
    return render(request, "core/about.html")
