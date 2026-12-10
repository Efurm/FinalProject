from django.contrib import admin

from .models import ListItem, ListMembership, WatchList


class ListMembershipInline(admin.TabularInline):
    model = ListMembership
    extra = 0


@admin.register(WatchList)
class WatchListAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "visibility", "created_at")
    list_filter = ("visibility",)
    search_fields = ("name", "owner__username")
    inlines = [ListMembershipInline]


@admin.register(ListItem)
class ListItemAdmin(admin.ModelAdmin):
    list_display = ("media_item", "watchlist", "added_by", "added_at")
    list_select_related = ("media_item", "watchlist", "added_by")
