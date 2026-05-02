from django.core.management.base import BaseCommand
from voyages.models import Voyage
from utilisateurs.models import Utilisateur

class Command(BaseCommand):
    help = "Set the agent for all voyages that have no agent"

    def handle(self, *args, **kwargs):
        agent = Utilisateur.objects.filter(type_utilisateur='agent').first()
        if not agent:
            self.stdout.write(self.style.ERROR("No agent found!"))
            return
        count = 0
        for voyage in Voyage.objects.filter(agent__isnull=True):
            voyage.agent = agent
            voyage.save()
            count += 1
        self.stdout.write(self.style.SUCCESS(f"Set agent for {count} voyages.")) 