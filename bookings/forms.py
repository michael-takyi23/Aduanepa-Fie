from datetime import timedelta

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone

from . import availability
from .models import Booking


class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="Enter a valid email address.")

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


def _slot_choices(extra_time=None):
    slots = availability.booking_slots()
    # When editing an older booking whose time is no longer a slot, keep it selectable
    if extra_time is not None and extra_time not in slots:
        slots = sorted(slots + [extra_time])
    return [(slot.strftime('%H:%M'), slot.strftime('%H:%M')) for slot in slots]


class BookingForm(forms.ModelForm):
    time = forms.TypedChoiceField(
        label='Time',
        coerce=lambda value: forms.TimeField().clean(value),
        help_text='Seatings last 2 hours.',
    )
    guests = forms.IntegerField(label='Guests', min_value=availability.MIN_GUESTS)

    class Meta:
        model = Booking
        fields = ['date', 'time', 'guests']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        current_time = self.instance.time if self.instance and self.instance.pk else None
        self.fields['time'].choices = _slot_choices(current_time)
        if current_time is not None:
            self.initial['time'] = current_time.strftime('%H:%M')

        today = timezone.localdate()
        last_day = today + timedelta(days=availability.MAX_DAYS_AHEAD)
        self.fields['date'].widget.attrs.update(
            {'min': today.isoformat(), 'max': last_day.isoformat()}
        )
        largest = availability.max_guests()
        if largest:
            self.fields['guests'].widget.attrs['max'] = largest
            self.fields['guests'].help_text = (
                f'Up to {largest} guests per table. For a larger group, book more than one table.'
            )

    def clean_date(self):
        date = self.cleaned_data.get('date')
        today = timezone.localdate()
        if date < today:
            raise forms.ValidationError('The booking date cannot be in the past.')
        if date > today + timedelta(days=availability.MAX_DAYS_AHEAD):
            raise forms.ValidationError(
                f'Bookings can be made up to {availability.MAX_DAYS_AHEAD} days ahead.'
            )
        return date

    def clean_guests(self):
        guests = self.cleaned_data.get('guests')
        largest = availability.max_guests()
        if largest and guests > largest:
            raise forms.ValidationError(
                f'Our largest table seats {largest}. For a larger group, book more than one table.'
            )
        return guests

    def clean(self):
        cleaned = super().clean()
        date = cleaned.get('date')
        time = cleaned.get('time')
        if date and time and date == timezone.localdate():
            if time <= timezone.localtime().time():
                self.add_error('time', 'This time has already passed. Please choose a later time.')
        return cleaned
