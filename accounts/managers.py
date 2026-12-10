from django.contrib.auth.models import UserManager as DjangoUserManager


class UserManager(DjangoUserManager):
    """Manager for the custom User model."""

    def get_by_natural_key(self, username):
        """Find a user by username, ignoring capitals (PRD story 4).

        Django's login backend calls this, so "mayachen" can log in as
        "MayaChen". The case-insensitive unique constraint on User guarantees
        at most one match.
        """
        return self.get(**{f"{self.model.USERNAME_FIELD}__iexact": username})
