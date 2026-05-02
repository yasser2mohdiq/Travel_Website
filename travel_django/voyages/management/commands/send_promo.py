from django.core.management.base import BaseCommand
from utilisateurs.models import Utilisateur
from voyages.models import Offer  # Make sure you have an Offer model for promotions
from voyages.utils import send_promotional_email

class Command(BaseCommand):
    help = 'Send promotional emails to all users'

    def handle(self, *args, **kwargs):
        offer = Offer.objects.latest('created_at')
        for user in Utilisateur.objects.all():
            send_promotional_email(user, offer)
        self.stdout.write(self.style.SUCCESS('Promotional emails sent to all users.')) 