from django import forms
from django.core.exceptions import ValidationError

from . import services
from .models import MAX_OPTIONS, MIN_OPTIONS


class PollForm(forms.Form):
    """Question field plus a variable list of `options` inputs (read from request.POST.getlist)."""

    question = forms.CharField(
        label="Soru",
        max_length=services.QUESTION_MAX,
        widget=forms.TextInput(attrs={"autofocus": True, "placeholder": "Bugün sinemaya mı gitsem, tiyatroya mı?"}),
        error_messages={"required": "Soru boş olamaz."},
    )

    def __init__(self, data=None, *args, **kwargs):
        super().__init__(data, *args, **kwargs)
        self.option_values = data.getlist("options")[: MAX_OPTIONS + 5] if data is not None else []
        self.option_errors = []

    def clean_question(self):
        try:
            return services.clean_question(self.cleaned_data["question"])
        except ValidationError as error:
            raise forms.ValidationError(error.messages)

    def clean(self):
        cleaned_data = super().clean()
        try:
            cleaned_data["options"] = services.clean_options(self.option_values)
        except ValidationError as error:
            self.option_errors = error.messages
            raise forms.ValidationError(error.messages)
        return cleaned_data

    def option_fields(self):
        """Values to render as option inputs: what the user sent, padded to the minimum."""
        values = list(self.option_values[:MAX_OPTIONS])
        while len(values) < MIN_OPTIONS:
            values.append("")
        return values
