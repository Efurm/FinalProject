from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class WatchpartyUserAdmin(UserAdmin):
    """Standard user admin plus the privacy setting.

    This is also where an admin resets a forgotten password (PRD story 8).
    """

    fieldsets = UserAdmin.fieldsets + (
        ("Privacy", {"fields": ("activity_visibility",)}),
    )
    list_display = UserAdmin.list_display + ("activity_visibility",)
