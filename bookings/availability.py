"""Booking rules and table availability for Aduanepa-Fie.

All the restaurant's booking rules live here so they are easy to find and change.
"""
from datetime import datetime, time, timedelta

from django.db import transaction
from django.db.models import Max

from .models import Booking, Table

# --- Booking rules -----------------------------------------------------------
OPENING_TIME = time(12, 0)        # first table that can be booked
LAST_BOOKING_TIME = time(21, 0)   # last table that can be booked
SLOT_MINUTES = 30                 # bookings start on the hour or half hour
SEATING_LENGTH = timedelta(hours=2)  # how long a booking keeps its table
MAX_DAYS_AHEAD = 90               # how far ahead guests can book
MIN_GUESTS = 1


def booking_slots():
    """Every bookable start time, e.g. 12:00, 12:30 ... 21:00."""
    slots = []
    current = datetime.combine(datetime.min.date(), OPENING_TIME)
    last = datetime.combine(datetime.min.date(), LAST_BOOKING_TIME)
    while current <= last:
        slots.append(current.time())
        current += timedelta(minutes=SLOT_MINUTES)
    return slots


def max_guests():
    """The largest party one table can seat (0 if no tables exist yet)."""
    return Table.objects.aggregate(largest=Max('capacity'))['largest'] or 0


def _window(date, start_time):
    start = datetime.combine(date, start_time)
    return start, start + SEATING_LENGTH


def busy_table_ids(date, start_time, exclude_booking=None):
    """IDs of tables already booked during the seating that would start at start_time.

    Two seatings clash when one starts before the other ends. Bookings next to
    each other (one ends at 20:00, the next starts at 20:00) do not clash.
    """
    start, end = _window(date, start_time)
    bookings = Booking.objects.filter(date=date)
    if exclude_booking is not None and exclude_booking.pk:
        bookings = bookings.exclude(pk=exclude_booking.pk)

    busy = set()
    for table_id, other_time in bookings.values_list('table_id', 'time'):
        other_start, other_end = _window(date, other_time)
        if other_start < end and start < other_end:
            busy.add(table_id)
    return busy


def find_available_table(date, start_time, guests, exclude_booking=None, prefer_table=None):
    """The best free table for the party, or None if every suitable table is taken.

    "Best" means the smallest table that fits, so large tables stay free for large
    groups. When editing a booking, its current table is kept if it is still free.
    """
    busy = busy_table_ids(date, start_time, exclude_booking)
    candidates = (
        Table.objects.filter(capacity__gte=guests)
        .exclude(id__in=busy)
        .order_by('capacity', 'number')
    )
    if prefer_table is not None and candidates.filter(pk=prefer_table.pk).exists():
        return prefer_table
    return candidates.first()


def save_booking_with_table(booking, prefer_table=None):
    """Assign a free table and save the booking in one step. Returns False if none is free.

    The suitable tables are locked while checking, so two guests booking the same
    slot at the same moment cannot both be given the same table (on PostgreSQL).
    """
    with transaction.atomic():
        list(Table.objects.select_for_update().filter(capacity__gte=booking.guests))
        table = find_available_table(
            booking.date,
            booking.time,
            booking.guests,
            exclude_booking=booking,
            prefer_table=prefer_table,
        )
        if table is None:
            return False
        booking.table = table
        booking.save()
        return True
