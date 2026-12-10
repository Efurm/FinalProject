from django.contrib.auth.forms import UserCreationForm

from .models import User


class SignUpForm(UserCreationForm):
    """Sign up with a username and password only; no email (PRD story 1).

    The inherited clean_username already rejects usernames that differ only in
    capitals; this form only changes the wording to the PRD's message (story 2).
    """

    class Meta(UserCreationForm.Meta):
        model = User
        error_messages = {
            "username": {"unique": "That username is taken."},
        }
