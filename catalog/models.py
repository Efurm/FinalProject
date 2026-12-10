from django.db import models


class MediaItem(models.Model):
    """A small local copy of a TMDB title (refreshed after 30 days; TMDB allows up to 6 months).

    User data points here by foreign key. Title data always comes from TMDB on
    the server, never from the browser.
    """

    class MediaType(models.TextChoices):
        MOVIE = "movie", "Movie"
        TV = "tv", "TV"

    media_type = models.CharField(max_length=5, choices=MediaType.choices)
    tmdb_id = models.PositiveIntegerField()
    title = models.CharField(max_length=255)
    poster_path = models.CharField(max_length=255, blank=True)
    release_date = models.DateField(null=True, blank=True)
    is_anime = models.BooleanField(default=False)
    last_fetched_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["media_type", "tmdb_id"], name="unique_media_item"),
        ]

    def __str__(self):
        return f"{self.title} ({self.get_media_type_display()})"

    @property
    def year(self):
        return str(self.release_date.year) if self.release_date else ""
