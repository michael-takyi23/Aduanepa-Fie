import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def send_booking_email(subject, message, recipient_email):
    """Send a booking email. Returns True if it was sent.

    A failed email must never break a booking: the booking is already saved
    (or about to be cancelled), so problems are logged instead of raised.
    """
    if not recipient_email:
        logger.info('Booking email not sent: the user has no email address.')
        return False
    try:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [recipient_email],
            fail_silently=False,
        )
        return True
    except Exception:
        logger.exception('Booking email could not be sent.')
        return False
