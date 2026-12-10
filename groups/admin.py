from django.contrib import admin

from .models import GroupInvite, GroupMembership, WatchGroup


class GroupMembershipInline(admin.TabularInline):
    model = GroupMembership
    extra = 0


@admin.register(WatchGroup)
class WatchGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "created_by", "created_at")
    search_fields = ("name", "created_by__username")
    inlines = [GroupMembershipInline]


@admin.register(GroupInvite)
class GroupInviteAdmin(admin.ModelAdmin):
    list_display = ("group", "invited_user", "invited_by", "status", "created_at")
    list_filter = ("status",)
    list_select_related = ("group", "invited_user", "invited_by")
