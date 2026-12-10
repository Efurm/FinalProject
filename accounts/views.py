from django.contrib.auth import login
from django.contrib.auth.decorators import login_not_required
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.permissions import can_see_activity, visible_lists_for
from friends import selectors
from tracking.models import WatchEntry

from .forms import SignUpForm
from .models import User


@login_not_required
def signup(request):
    """Create an account, log the new user in and send them home."""
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("core:home")
    else:
        form = SignUpForm()
    return render(request, "accounts/signup.html", {"form": form})


def profile_context(viewer, owner):
    """What `viewer` may see on `owner`'s profile, decided by can_see_activity (PRD stories 11-14)."""
    state, friend_request = selectors.relationship(viewer, owner)
    context = {"owner": owner, "relationship": state, "friend_request": friend_request,
               "can_see": can_see_activity(viewer, owner),
               # Lists are governed by each list's own visibility, not the activity setting.
               "visible_lists": visible_lists_for(viewer).filter(owner=owner, group__isnull=True).order_by("name")}
    if context["can_see"]:
        entries = (
            WatchEntry.objects.filter(user=owner).select_related("media_item").order_by("-updated_at")
        )
        context["groups"] = [
            (status, [e for e in entries if e.status == status.value]) for status in WatchEntry.Status
        ]
        if state != "self":
            context["in_common"] = selectors.titles_in_common(viewer, owner)
    return context


def profile(request, username):
    """A user's read-only profile page (looked up ignoring capitals)."""
    owner = get_object_or_404(User, username__iexact=username)
    return render(request, "accounts/profile.html", profile_context(request.user, owner))


@require_POST
def privacy(request, username):
    """Change your own privacy setting (PRD story 15). Anyone else's profile gives 404."""
    if username.lower() != request.user.username.lower():
        raise Http404("Not your profile.")
    value = request.POST.get("activity_visibility")
    if value not in User.ActivityVisibility.values:
        return HttpResponseBadRequest("Invalid privacy setting.")
    request.user.activity_visibility = value
    request.user.save(update_fields=["activity_visibility"])
    return redirect("accounts:profile", username=request.user.username)
