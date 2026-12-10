from django.contrib.auth.decorators import login_not_required
from django.shortcuts import render


@login_not_required
def home(request):
    """Public landing page. Becomes the dashboard for logged-in users in Phase 4."""
    return render(request, "core/home.html")


@login_not_required
def about(request):
    """Public page explaining Watchparty and crediting TMDB."""
    return render(request, "core/about.html")
