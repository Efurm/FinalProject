from django import template

from tracking.models import WatchEntry

register = template.Library()


@register.simple_tag
def status_options():
    """[(value, label), ...] for the status menu, in display order."""
    return WatchEntry.Status.choices


@register.filter
def status_label(value):
    """"watching" -> "Watching"; empty -> "Track"."""
    return WatchEntry.Status(value).label if value else "Track"


@register.simple_tag
def rating_options():
    """The allowed ratings, 1 to 10."""
    return range(1, 11)


@register.filter
def is_rateable(status):
    """Ratings are shown and allowed only for Completed and Dropped titles (PRD story 29)."""
    return status in (WatchEntry.Status.COMPLETED, WatchEntry.Status.DROPPED)
