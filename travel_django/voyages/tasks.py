from celery import shared_task
from django.utils import timezone
from .models import Reservation
from .utils import send_reservation_reminder

@shared_task
def send_reminders():
    from datetime import timedelta
    now = timezone.now()
    reminder_time = now + timedelta(hours=72)
    reservations = Reservation.objects.filter(
        voyage__date_depart=reminder_time.date(),
        rappel_envoye=False
    )
    for reservation in reservations:
        send_reservation_reminder(reservation)
        reservation.rappel_envoye = True
        reservation.save() 