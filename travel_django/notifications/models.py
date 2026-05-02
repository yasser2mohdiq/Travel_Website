from django.db import models
from django.utils import timezone
from utilisateurs.models import Utilisateur
from voyages.models import Voyage, Reservation
from django.conf import settings

class Notification(models.Model):
    TYPES = (
        ('systeme', 'Système'),
        ('reservation', 'Réservation'),
        ('modification', 'Modification'),
        ('annulation', 'Annulation'),
    )

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    type = models.CharField(max_length=20, choices=TYPES)
    titre = models.CharField(max_length=200)
    message = models.TextField()
    est_lue = models.BooleanField(default=False)
    date_creation = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.titre} - {self.utilisateur.get_full_name()}"

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'notification'
        verbose_name_plural = 'notifications'

    def marquer_comme_lu(self):
        self.est_lue = True
        self.save()

    @classmethod
    def creer_notification_reservation(cls, reservation):
        """Crée une notification pour une nouvelle réservation"""
        return cls.objects.create(
            utilisateur=reservation.utilisateur,
            type='reservation',
            titre='Nouvelle réservation confirmée',
            message=f'Votre réservation pour {reservation.voyage.nom} a été confirmée.',
            voyage=reservation.voyage,
            reservation=reservation
        )

    @classmethod
    def creer_notification_rappel(cls, reservation):
        """Crée un rappel pour un voyage à venir"""
        return cls.objects.create(
            utilisateur=reservation.utilisateur,
            type='rappel',
            titre='Rappel de voyage',
            message=f'Votre voyage {reservation.voyage.nom} commence dans 3 jours.',
            voyage=reservation.voyage,
            reservation=reservation
        )

    @classmethod
    def creer_notification_paiement(cls, reservation):
        """Crée une notification pour un paiement"""
        return cls.objects.create(
            utilisateur=reservation.utilisateur,
            type='paiement',
            titre='Paiement confirmé',
            message=f'Le paiement pour votre voyage {reservation.voyage.nom} a été confirmé.',
            voyage=reservation.voyage,
            reservation=reservation
        )

class ModeleEmail(models.Model):
    nom = models.CharField(max_length=100, unique=True, verbose_name="Nom")
    sujet = models.CharField(max_length=200, verbose_name="Sujet")
    contenu = models.TextField(verbose_name="Contenu")
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Modèle d'email"
        verbose_name_plural = "Modèles d'email"
    
    def __str__(self):
        return self.nom
