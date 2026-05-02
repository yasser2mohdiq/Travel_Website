from django.core.management.base import BaseCommand
from voyages.models import CategorieVoyage

class Command(BaseCommand):
    help = 'Crée les catégories de voyage par défaut'

    def handle(self, *args, **kwargs):
        categories = [
            {
                'nom': 'Plage',
                'description': 'Voyages au bord de la mer avec plages et activités balnéaires'
            },
            {
                'nom': 'Montagne',
                'description': 'Voyages en montagne avec randonnées et sports d\'hiver'
            },
            {
                'nom': 'Culture',
                'description': 'Voyages culturels avec visites de musées et sites historiques'
            },
            {
                'nom': 'Aventure',
                'description': 'Voyages d\'aventure avec activités sportives et découvertes'
            },
            {
                'nom': 'Détente',
                'description': 'Voyages de détente avec spa et bien-être'
            },
            {
                'nom': 'Gastronomie',
                'description': 'Voyages gastronomiques avec découverte des spécialités locales'
            }
        ]

        for categorie in categories:
            CategorieVoyage.objects.get_or_create(
                nom=categorie['nom'],
                defaults={'description': categorie['description']}
            )
            self.stdout.write(
                self.style.SUCCESS(f'Catégorie "{categorie["nom"]}" créée avec succès')
            ) 