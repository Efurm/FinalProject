from django.contrib import admin

from .models import MediaItem


@admin.register(MediaItem)
class MediaItemAdmin(admin.ModelAdmin):
    list_display = ("title", "media_type", "tmdb_id", "release_date", "is_anime", "last_fetched_at")
    list_filter = ("media_type", "is_anime")
    search_fields = ("title",)
