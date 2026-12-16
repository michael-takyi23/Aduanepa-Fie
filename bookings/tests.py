from datetime import datetime, time, timedelta
from unittest import mock
from zoneinfo import ZoneInfo

import cloudinary
from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from . import availability
from .forms import BookingForm
from .models import Booking, MenuItem, Table

# Every test runs as if it were 10:00 on Monday 10 June 2030 in Leipzig
BERLIN = ZoneInfo('Europe/Berlin')
FAKE_NOW = datetime(2030, 6, 10, 10, 0, tzinfo=BERLIN)
TODAY = FAKE_NOW.date()
TOMORROW = TODAY + timedelta(days=1)


class FrozenTimeTestCase(TestCase):
    """Base class: fixes "now" and creates the restaurant's 10 tables (5 for 2, 5 for 4)."""

    def setUp(self):
        patcher = mock.patch('django.utils.timezone.now', return_value=FAKE_NOW)
        patcher.start()
        self.addCleanup(patcher.stop)
        for number in range(1, 11):
            Table.objects.create(number=number, capacity=2 if number <= 5 else 4)
        self.user = User.objects.create_user('ama', 'ama@example.com', 'a-strong-password-123')

    def book(self, table_number, booking_date=TOMORROW, start=time(19, 0), guests=2, user=None):
        return Booking.objects.create(
            user=user or self.user,
            table=Table.objects.get(number=table_number),
            date=booking_date,
            time=start,
            guests=guests,
        )

    def form(self, booking_date=TOMORROW, start='19:00', guests=2, instance=None):
        return BookingForm(
            data={'date': booking_date.isoformat(), 'time': start, 'guests': guests},
            instance=instance,
        )


class AvailabilityTests(FrozenTimeTestCase):

    def test_overlapping_seating_blocks_the_table(self):
        self.book(1, start=time(19, 0))
        # 20:00 is inside the 19:00-21:00 seating, so table 1 is busy
        self.assertIn(Table.objects.get(number=1).id,
                      availability.busy_table_ids(TOMORROW, time(20, 0)))

    def test_back_to_back_seatings_do_not_clash(self):
        self.book(1, start=time(19, 0))
        # A 21:00 seating starts exactly when the 19:00 one ends
        self.assertNotIn(Table.objects.get(number=1).id,
                         availability.busy_table_ids(TOMORROW, time(21, 0)))

    def test_bookings_on_other_days_or_times_do_not_block_a_table(self):
        # The old code wrongly treated table 1 as full here: it has a booking on the
        # date (at another time) and a booking at the time (on another date)
        self.book(1, booking_date=TOMORROW, start=time(12, 0))
        self.book(1, booking_date=TOMORROW + timedelta(days=1), start=time(19, 0))
        table = availability.find_available_table(TOMORROW, time(19, 0), 2)
        self.assertEqual(table.number, 1)

    def test_smallest_suitable_table_is_chosen(self):
        self.assertEqual(availability.find_available_table(TOMORROW, time(19, 0), 2).capacity, 2)
        self.assertEqual(availability.find_available_table(TOMORROW, time(19, 0), 3).capacity, 4)

    def test_large_table_is_used_when_small_ones_are_full(self):
        for number in range(1, 6):
            self.book(number)
        self.assertEqual(availability.find_available_table(TOMORROW, time(19, 0), 2).number, 6)

    def test_no_table_when_everything_is_booked(self):
        for number in range(1, 11):
            self.book(number)
        self.assertIsNone(availability.find_available_table(TOMORROW, time(19, 30), 2))

    def test_editing_keeps_the_current_table_when_it_is_still_free(self):
        booking = self.book(3, start=time(19, 0))
        table = availability.find_available_table(
            TOMORROW, time(19, 0), 2, exclude_booking=booking, prefer_table=booking.table)
        self.assertEqual(table.number, 3)

    def test_slots_cover_opening_hours_in_half_hours(self):
        slots = availability.booking_slots()
        self.assertEqual(slots[0], time(12, 0))
        self.assertEqual(slots[-1], time(21, 0))
        self.assertEqual(len(slots), 19)

    def test_max_guests_is_the_largest_table(self):
        self.assertEqual(availability.max_guests(), 4)


class BookingFormTests(FrozenTimeTestCase):

    def test_valid_booking(self):
        self.assertTrue(self.form().is_valid())

    def test_guests_must_be_at_least_one(self):
        for guests in (0, -3):
            with self.subTest(guests=guests):
                self.assertIn('guests', self.form(guests=guests).errors)

    def test_guests_cannot_exceed_the_largest_table(self):
        self.assertTrue(self.form(guests=4).is_valid())
        self.assertIn('guests', self.form(guests=5).errors)

    def test_time_must_be_an_opening_hours_slot(self):
        for start in ('03:00', '11:30', '21:30', '19:15'):
            with self.subTest(start=start):
                self.assertIn('time', self.form(start=start).errors)

    def test_date_cannot_be_in_the_past(self):
        self.assertIn('date', self.form(booking_date=TODAY - timedelta(days=1)).errors)

    def test_date_cannot_be_too_far_ahead(self):
        limit = TODAY + timedelta(days=availability.MAX_DAYS_AHEAD)
        self.assertTrue(self.form(booking_date=limit).is_valid())
        self.assertIn('date', self.form(booking_date=limit + timedelta(days=1)).errors)

    def test_earlier_today_is_rejected_and_later_today_accepted(self):
        # It is 10:00, the restaurant opens at 12:00
        self.assertTrue(self.form(booking_date=TODAY, start='12:00').is_valid())
        with mock.patch('django.utils.timezone.now',
                        return_value=datetime(2030, 6, 10, 13, 0, tzinfo=BERLIN)):
            self.assertIn('time', self.form(booking_date=TODAY, start='12:30').errors)

    def test_edit_form_preselects_the_current_time(self):
        booking = self.book(1, start=time(19, 30))
        form = BookingForm(instance=booking)
        self.assertEqual(form.initial['time'], '19:30')


class BookingViewTests(FrozenTimeTestCase):

    def setUp(self):
        super().setUp()
        self.client.login(username='ama', password='a-strong-password-123')

    def post_booking(self, **fields):
        data = {'date': TOMORROW.isoformat(), 'time': '19:00', 'guests': 2}
        data.update(fields)
        return self.client.post(reverse('create_booking'), data)

    def test_pages_require_login(self):
        self.client.logout()
        for name in ('create_booking', 'my_bookings'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 302)
                self.assertIn('/accounts/login/', response['Location'])

    def test_create_booking_assigns_a_table_and_sends_an_email(self):
        response = self.post_booking()
        self.assertRedirects(response, reverse('my_bookings'))
        booking = Booking.objects.get()
        self.assertEqual(booking.table.capacity, 2)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Table: 1', mail.outbox[0].body)

    def test_full_slot_shows_a_message_and_saves_nothing(self):
        for number in range(1, 11):
            self.book(number, user=User.objects.create_user(f'guest{number}'))
        response = self.post_booking()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'no table for 2 is free')
        self.assertEqual(Booking.objects.filter(user=self.user).count(), 0)

    def test_two_bookings_for_the_same_slot_get_different_tables(self):
        self.post_booking()
        self.post_booking()
        tables = set(Booking.objects.values_list('table__number', flat=True))
        self.assertEqual(len(tables), 2)

    def test_a_failing_email_does_not_break_the_booking(self):
        with mock.patch('bookings.utils.send_mail', side_effect=RuntimeError('mail down')):
            response = self.post_booking()
        self.assertRedirects(response, reverse('my_bookings'))
        self.assertEqual(Booking.objects.count(), 1)

    def test_changing_only_the_guests_keeps_the_table(self):
        booking = self.book(3)
        response = self.client.post(reverse('update_booking', args=[booking.id]),
                                    {'date': TOMORROW.isoformat(), 'time': '19:00', 'guests': 1})
        self.assertRedirects(response, reverse('my_bookings'))
        booking.refresh_from_db()
        self.assertEqual((booking.table.number, booking.guests), (3, 1))

    def test_moving_to_a_full_slot_is_refused_and_nothing_changes(self):
        booking = self.book(1, start=time(13, 0))
        other = User.objects.create_user('kofi')
        for number in range(1, 11):
            self.book(number, start=time(19, 0), user=other)
        response = self.client.post(reverse('update_booking', args=[booking.id]),
                                    {'date': TOMORROW.isoformat(), 'time': '19:00', 'guests': 2})
        self.assertContains(response, 'no table for 2 is free')
        booking.refresh_from_db()
        self.assertEqual(booking.time, time(13, 0))

    def test_cannot_see_edit_or_cancel_someone_elses_booking(self):
        other = self.book(1, user=User.objects.create_user('kofi'))
        for name in ('booking_detail', 'update_booking', 'cancel_booking'):
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name, args=[other.id])).status_code, 404)

    def test_cancel_asks_first_then_deletes(self):
        booking = self.book(1)
        url = reverse('cancel_booking', args=[booking.id])
        self.assertContains(self.client.get(url), 'Are you sure')
        self.assertTrue(Booking.objects.filter(pk=booking.pk).exists())
        self.assertRedirects(self.client.post(url), reverse('my_bookings'))
        self.assertFalse(Booking.objects.filter(pk=booking.pk).exists())

    def test_my_bookings_lists_upcoming_with_edit_links_and_past_separately(self):
        upcoming = self.book(1)
        past = self.book(2, booking_date=TODAY - timedelta(days=3))
        response = self.client.get(reverse('my_bookings'))
        self.assertEqual(list(response.context['upcoming']), [upcoming])
        self.assertEqual(list(response.context['past']), [past])
        self.assertContains(response, reverse('update_booking', args=[upcoming.id]))
        self.assertNotContains(response, reverse('update_booking', args=[past.id]))

    def test_unknown_page_returns_a_real_404(self):
        self.assertEqual(self.client.get('/no-such-page/').status_code, 404)

    def test_error_messages_use_the_bootstrap_danger_style(self):
        for number in range(1, 11):
            self.book(number, user=User.objects.create_user(f'guest{number}'))
        self.assertContains(self.post_booking(), 'alert-danger')

    def test_booking_detail_page(self):
        booking = self.book(4, start=time(20, 30))
        response = self.client.get(reverse('booking_detail', args=[booking.id]))
        self.assertContains(response, '20:30')
        self.assertContains(response, 'Table: 4')


class PublicPageTests(FrozenTimeTestCase):

    def setUp(self):
        super().setUp()
        MenuItem.objects.create(name='Waakye', description='Rice and beans', price='11.99', image='')

    def test_home_shows_the_dishes_and_the_real_booking_rules(self):
        response = self.client.get(reverse('home'))
        self.assertContains(response, 'Waakye')
        self.assertContains(response, '12:00 to 21:00')
        self.assertContains(response, 'Up to 4')

    def test_menu_shows_name_description_and_price(self):
        response = self.client.get(reverse('menu'))
        for text in ('Waakye', 'Rice and beans', '11.99'):
            self.assertContains(response, text)

    def test_dish_photos_come_from_cloudinary_at_a_small_size(self):
        MenuItem.objects.create(name='Kelewele', description='Plantain', price='8.99',
                                image='aduanepa-fie/menu/kelewele')
        before = cloudinary.config().cloud_name
        self.addCleanup(lambda: cloudinary.config(cloud_name=before))
        cloudinary.config(cloud_name='demo')
        response = self.client.get(reverse('menu'))
        self.assertContains(response, 'https://res.cloudinary.com/demo/')
        self.assertContains(response, 'w_800')

    def test_visitor_can_sign_up_and_is_sent_back_to_log_in(self):
        self.assertContains(self.client.get(reverse('register')), 'anywhere else')
        response = self.client.post(reverse('register'), {
            'username': 'kofi', 'email': 'kofi@example.com',
            'password1': 'a-strong-password-123', 'password2': 'a-strong-password-123',
        })
        self.assertRedirects(response, reverse('login'))
        self.assertTrue(User.objects.filter(username='kofi').exists())

    def test_every_page_says_it_is_a_demo(self):
        for name in ('home', 'menu', 'login', 'register'):
            with self.subTest(page=name):
                self.assertContains(self.client.get(reverse(name)), 'demo site')
