from django import forms

from .models import WatchList


class WatchListForm(forms.ModelForm):
    """Create or rename a list."""

    class Meta:
        model = WatchList
        fields = ["name"]

    def __init__(self, *args, owner, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner

    def clean_name(self):
        """Names are unique per owner, ignoring capitals (PRD story 48)."""
        name = self.cleaned_data["name"].strip()
        duplicates = WatchList.objects.filter(owner=self.owner, name__iexact=name)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError("You already have a list with that name.")
        return name
