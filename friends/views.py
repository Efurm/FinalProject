from django.contrib.auth import get_user_model
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST

from . import selectors
from .models import FriendRequest

User = get_user_model()

UNFRIEND_NOTE = "You'll stay in any shared lists or groups. Leave them separately if you want."


def _send_result(user, username):
    """Apply the send rules (PRD stories 36-43) and return the message to show."""
    target = User.objects.filter(username__iexact=username).first()
    if target is None:
        return "No user with that username"
    if target == user:
        return "You can't friend yourself"

    existing = FriendRequest.objects.filter(
        Q(from_user=user, to_user=target) | Q(from_user=target, to_user=user)
    ).first()
    if existing is None:
        FriendRequest.objects.create(from_user=user, to_user=target)
        return f"Friend request sent to {target.username}"
    if existing.status == FriendRequest.Status.ACCEPTED:
        return "You're already friends"
    if existing.from_user == target:
        # They already asked you: sending back accepts their request (story 41).
        existing.status = FriendRequest.Status.ACCEPTED
        existing.save(update_fields=["status"])
        return f"You and {target.username} are now friends"
    return "Request already pending"


def _incoming_request(request, pk):
    """One of the user's own pending incoming requests; anything else is a 404 (PRD story 40)."""
    return get_object_or_404(
        FriendRequest, pk=pk, to_user=request.user, status=FriendRequest.Status.PENDING
    )


def _page_context(user, message=""):
    incoming = selectors.incoming_requests(user)
    return {
        "message": message,
        "incoming": incoming,
        "outgoing": selectors.outgoing_requests(user),
        "friends": selectors.friends_of(user),
        "friend_request_count": incoming.count(),
        "unfriend_note": UNFRIEND_NOTE,
    }


def _content_response(request, message="", other=None):
    """Answer with the piece of page the action came from, plus the sidebar badge out-of-band.

    context=profile -> the profile's friend button for `other`; context=dashboard -> the
    dashboard Friends card; otherwise the Friends page content.
    """
    where = request.POST.get("context")
    if where == "profile" and other is not None:
        from accounts.views import profile_context

        context = {**profile_context(request.user, other), "message": message}
        piece = render_to_string("accounts/profile.html#friend_action", context, request)
    elif where == "dashboard":
        from core.dashboard import friends_card_context

        context = {**friends_card_context(request.user), "message": message}
        piece = render_to_string("core/partials/friends_card.html", context, request)
    else:
        context = {**_page_context(request.user, message), "oob_badge": True}
        return render(request, "friends/index.html#friends_content", context)
    badge = render_to_string(
        "friends/index.html#badge",
        {"friend_request_count": selectors.incoming_requests(request.user).count(), "oob_badge": True},
        request,
    )
    return HttpResponse(piece + badge)


def index(request):
    """The Friends page: add by exact username, requests, and your friends (PRD stories 36-46)."""
    return render(request, "friends/index.html", _page_context(request.user))


@require_POST
def send(request):
    """Send a friend request by exact username (capitals ignored). No user browsing (story 38)."""
    username = request.POST.get("username", "").strip()
    message = _send_result(request.user, username)
    return _content_response(request, message, User.objects.filter(username__iexact=username).first())


@require_POST
def accept(request, pk):
    """Accept a friend request sent to you."""
    friend_request = _incoming_request(request, pk)
    friend_request.status = FriendRequest.Status.ACCEPTED
    friend_request.save(update_fields=["status"])
    return _content_response(
        request, f"You and {friend_request.from_user.username} are now friends", friend_request.from_user
    )


@require_POST
def decline(request, pk):
    """Decline a request sent to you. The row is deleted so a new request can come later (story 46)."""
    friend_request = _incoming_request(request, pk)
    sender = friend_request.from_user
    friend_request.delete()
    return _content_response(request, f"Declined {sender.username}'s request", sender)


@require_POST
def unfriend(request, username):
    """End a friendship from either side. Only the friendship is removed (story 45)."""
    other = get_object_or_404(User, username__iexact=username)
    deleted, _ = FriendRequest.objects.filter(
        Q(from_user=request.user, to_user=other) | Q(from_user=other, to_user=request.user),
        status=FriendRequest.Status.ACCEPTED,
    ).delete()
    if not deleted:
        raise Http404("Not friends.")
    return _content_response(request, f"You and {other.username} are no longer friends. {UNFRIEND_NOTE}", other)
