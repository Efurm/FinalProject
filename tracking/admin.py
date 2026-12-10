from django.contrib import admin

from .models import WatchEntry


@admin.register(WatchEntry)
class WatchEntryAdmin(admin.ModelAdmin):
    list_display = ("user", "media_item", "status", "rating", "updated_at")
    list_filter = ("status",)
    search_fields = ("user__username", "media_item__title")
    list_select_related = ("user", "media_item")
