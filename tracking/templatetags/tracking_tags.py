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
