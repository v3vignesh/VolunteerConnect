from django import forms
from django.core.exceptions import ValidationError
from .models import Event, Shift, Zone

class EventForm(forms.ModelForm):
    starts_at = forms.DateTimeField(widget=forms.DateTimeInput(attrs={"type":"datetime-local"}), input_formats=["%Y-%m-%dT%H:%M"])
    ends_at = forms.DateTimeField(widget=forms.DateTimeInput(attrs={"type":"datetime-local"}), input_formats=["%Y-%m-%dT%H:%M"])
    class Meta:
        model = Event
        fields = ["title","description","location_label","starts_at","ends_at","published"]
        widgets = {"description": forms.Textarea(attrs={"rows":3})}
    def clean(self):
        data = super().clean()
        if data.get("starts_at") and data.get("ends_at") and data["ends_at"] <= data["starts_at"]:
            raise ValidationError("End time must be later than start time.")
        return data

class ShiftForm(forms.ModelForm):
    starts_at = forms.DateTimeField(widget=forms.DateTimeInput(attrs={"type":"datetime-local"}), input_formats=["%Y-%m-%dT%H:%M"])
    ends_at = forms.DateTimeField(widget=forms.DateTimeInput(attrs={"type":"datetime-local"}), input_formats=["%Y-%m-%dT%H:%M"])
    class Meta:
        model = Shift
        fields = ["event","zone","title","description","starts_at","ends_at","capacity","required_role","published"]
        widgets = {"description": forms.Textarea(attrs={"rows":3})}
    def clean(self):
        data = super().clean()
        if data.get("ends_at") and data.get("starts_at") and data["ends_at"] <= data["starts_at"]:
            raise ValidationError("Shift end must be later than its start.")
        if data.get("capacity") is not None and data["capacity"] < 1:
            raise ValidationError("Capacity must be at least 1.")
        return data
