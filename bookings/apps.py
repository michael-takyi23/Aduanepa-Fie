from django.apps import AppConfig


class BookingsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'bookings'
    # The restaurant tables and menu are loaded with "python manage.py populate_db",
    # which build.sh runs on every deploy. It is deliberately not run automatically
    # after migrations, so test databases start empty.
