from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Booking, Table, MenuItem
from .forms import BookingForm
from django.utils import timezone
from . import availability
from .availability import save_booking_with_table
from .utils import send_booking_email
from .forms import CustomUserCreationForm


# Create your views here.

def home(request):
    return render(request, 'home.html', {
        'menu_items': MenuItem.objects.order_by('id'),
        'opening_time': availability.OPENING_TIME,
        'last_booking_time': availability.LAST_BOOKING_TIME,
        'seating_hours': int(availability.SEATING_LENGTH.total_seconds() // 3600),
        'max_guests': availability.max_guests(),
        'max_days_ahead': availability.MAX_DAYS_AHEAD,
    })

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Registration successful! Please log in.')
            return redirect('login')
    else:
        form = CustomUserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

def _booking_summary(booking):
    return (
        f"Date: {booking.date:%A, %d %B %Y}\n"
        f"Time: {booking.time:%H:%M}\n"
        f"Guests: {booking.guests}\n"
        f"Table: {booking.table.number}\n"
    )


NO_TABLE_MESSAGE = (
    'Sorry, no table for {guests} is free at {time:%H:%M} on {date:%d %B}. '
    'Please try another time or date.'
)


@login_required
def create_booking(request):
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.user = request.user
            if save_booking_with_table(booking):
                send_booking_email(
                    'Booking Confirmation',
                    f"Dear {request.user.username},\n\n"
                    f"Your booking has been confirmed:\n{_booking_summary(booking)}\n"
                    f"We look forward to hosting you at Aduanepa Fie!",
                    request.user.email,
                )
                messages.success(request, 'Booking created successfully!')
                return redirect('my_bookings')
            messages.error(request, NO_TABLE_MESSAGE.format(
                guests=booking.guests, time=booking.time, date=booking.date))
    else:
        form = BookingForm()
    return render(request, 'create_booking.html', {'form': form})


@login_required
def my_bookings(request):
    today = timezone.localdate()
    bookings = Booking.objects.filter(user=request.user).select_related('table')
    return render(request, 'my_bookings.html', {
        'upcoming': bookings.filter(date__gte=today).order_by('date', 'time'),
        'past': bookings.filter(date__lt=today).order_by('-date', '-time'),
    })

@login_required
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if request.method == 'POST':
        # Send cancellation email
        subject = "Booking Cancellation"
        message = (
            f"Dear {request.user.username},\n\n"
            f"Your booking has been cancelled:\n"
            f"Date: {booking.date}\n"
            f"Time: {booking.time}\n\n"
            f"We hope to see you again at Aduanepa Fie!"
        )
        send_booking_email(subject, message, request.user.email)
        booking.delete()
        messages.success(request, 'Booking cancelled successfully!')
        return redirect('my_bookings')
    return render(request, 'cancel_booking.html', {'booking': booking})

def menu(request):
    menu_items = MenuItem.objects.order_by('id')
    return render(request, 'menu.html', {'menu_items': menu_items})

@login_required
def booking_detail(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    return render(request, 'booking_detail.html', {'booking': booking})    

@login_required
def update_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    current_table = booking.table
    if request.method == 'POST':
        form = BookingForm(request.POST, instance=booking)
        if form.is_valid():
            updated_booking = form.save(commit=False)
            # Keep the current table if it is still free at the new time
            if save_booking_with_table(updated_booking, prefer_table=current_table):
                send_booking_email(
                    'Booking Updated',
                    f"Dear {request.user.username},\n\n"
                    f"Your booking has been changed:\n{_booking_summary(updated_booking)}\n"
                    f"We look forward to hosting you at Aduanepa Fie!",
                    request.user.email,
                )
                messages.success(request, 'Booking updated successfully!')
                return redirect('my_bookings')
            messages.error(request, NO_TABLE_MESSAGE.format(
                guests=updated_booking.guests, time=updated_booking.time,
                date=updated_booking.date))
    else:
        form = BookingForm(instance=booking)

    return render(request, 'update_booking.html', {'form': form, 'booking': booking})
