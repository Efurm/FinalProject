from django import forms

from .models import WatchGroup


class WatchGroupForm(forms.ModelForm):
    """Create a watch group."""

    class Meta:
        model = WatchGroup
        fields = ["name", "description"]

    def __init__(self, *args, creator, **kwargs):
        super().__init__(*args, **kwargs)
        self.creator = creator

    def clean_name(self):
        """Group names are unique per creator, ignoring capitals (PRD story 63)."""
        name = self.cleaned_data["name"].strip()
        if WatchGroup.objects.filter(created_by=self.creator, name__iexact=name).exists():
            raise forms.ValidationError("You already have a group with that name.")
        return name
