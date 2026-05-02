from django.core.management.base import BaseCommand
from django.utils import timezone
from voyages.models import Voyage, Reservation
from voyages.utils import send_reservation_reminder

class Command(BaseCommand):
    help = 'Send email reminders to users for voyages departing in 72 hours.'

    def handle(self, *args, **kwargs):
        target_date = timezone.now().date() + timezone.timedelta(days=3)
        voyages = Voyage.objects.filter(date_depart=target_date)
        count = 0
        for voyage in voyages:
            reservations = Reservation.objects.filter(voyage=voyage, rappel_envoye=False)
            for res in reservations:
                send_reservation_reminder(res)
                res.rappel_envoye = True
                res.save()
                count += 1
        self.stdout.write(self.style.SUCCESS(f"{count} reminder emails sent for voyages departing in 72h.")) 