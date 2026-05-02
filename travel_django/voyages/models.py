from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from utilisateurs.models import Utilisateur
from django.conf import settings
import os
from uuid import uuid4
from django.core.exceptions import ValidationError

def validate_file_name_length(value):
    if value:
        print(f"Nom du fichier original: {value.name}")
        print(f"Longueur du nom: {len(value.name)}")
        if len(value.name) > 100:
            # Obtenir l'extension du fichier
            ext = value.name.split('.')[-1]
            # Limiter le nom à 90 caractères (pour laisser de la place pour l'extension)
            basename = value.name[:-len(ext)-1][:90]
            # Créer le nouveau nom de fichier
            new_name = f"{basename}.{ext}"
            print(f"Nouveau nom: {new_name}")
            print(f"Longueur du nouveau nom: {len(new_name)}")
            value.name = new_name

def image_voyage_path(instance, filename):
    # Récupérer l'extension du fichier
    ext = filename.split('.')[-1]
    # Générer un nom unique avec uuid4 (8 caractères)
    unique_filename = f"{uuid4().hex[:8]}.{ext}"
    # Retourner le chemin (sera comme 'voyages/12345678.jpg')
    return os.path.join('voyages', unique_filename)

class CategorieVoyage(models.Model):
    nom = models.CharField(max_length=100, verbose_name="Nom")
    description = models.TextField(verbose_name="Description")
    
    class Meta:
        verbose_name = "Catégorie de voyage"
        verbose_name_plural = "Catégories de voyage"
    
    def __str__(self):
        return self.nom

class Voyage(models.Model):
    titre = models.CharField(max_length=200, verbose_name="Nom du voyage")
    description = models.TextField(verbose_name="Description détaillée")
    lieu_depart = models.CharField(max_length=100, verbose_name="Lieu de départ", null=True, blank=True)
    destination = models.CharField(max_length=100, verbose_name="Destination")
    date_depart = models.DateField(verbose_name="Date de départ")
    date_retour = models.DateField(verbose_name="Date de retour")
    prix = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix par personne")
    places_disponibles = models.PositiveIntegerField(verbose_name="Nombre de places disponibles")
    image = models.ImageField(
        upload_to=image_voyage_path,
        verbose_name="Photo du voyage",
        null=True,
        blank=True,
        validators=[validate_file_name_length]
    )
    categories = models.ManyToManyField(
        CategorieVoyage,
        related_name='voyages',
        verbose_name="Types de voyage",
        blank=False
    )
    agent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='voyages_geres',
        verbose_name="Agent responsable"
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.titre

    def est_complet(self):
        return self.places_disponibles <= 0

    def est_a_venir(self):
        return self.date_depart > timezone.now().date()

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'voyage'
        verbose_name_plural = 'voyages'

class OptionVoyage(models.Model):
    voyage = models.ForeignKey(Voyage, on_delete=models.CASCADE, related_name='options', verbose_name="Voyage")
    nom = models.CharField(max_length=100, verbose_name="Nom de l'option")
    description = models.TextField(verbose_name="Description")
    prix = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="Prix"
    )
    
    class Meta:
        verbose_name = "Option de voyage"
        verbose_name_plural = "Options de voyage"
    
    def __str__(self):
        return f"{self.nom} - {self.voyage.titre}"

class Itineraire(models.Model):
    voyage = models.ForeignKey(Voyage, on_delete=models.CASCADE, related_name='points_itineraire', verbose_name="Voyage")
    jour = models.PositiveIntegerField(verbose_name="Jour")
    nom = models.CharField(max_length=200, verbose_name="Nom")
    description = models.TextField(verbose_name="Description")
    
    class Meta:
        verbose_name = "Point d'itinéraire"
        verbose_name_plural = "Points d'itinéraire"
        ordering = ['jour']
    
    def __str__(self):
        return f"Jour {self.jour} - {self.nom}"

class Reservation(models.Model):
    STATUT_CHOIX = (
        ('en_attente', 'En attente'),
        ('confirmee', 'Confirmée'),
        ('refusee', 'Refusée'),
        ('annulee', 'Annulée'),
    )
    
    voyage = models.ForeignKey(Voyage, on_delete=models.CASCADE)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    
    # Informations personnelles
    nom = models.CharField(max_length=100, verbose_name="Nom", default="")
    prenom = models.CharField(max_length=100, verbose_name="Prénom", default="")
    email = models.EmailField(verbose_name="Email", default="")
    telephone = models.CharField(max_length=20, verbose_name="Numéro de téléphone", default="")
    
    # Informations sur les voyageurs
    nombre_personnes = models.PositiveIntegerField(verbose_name="Nombre total de personnes")
    nombre_adultes = models.PositiveIntegerField(verbose_name="Nombre d'adultes", default=1)
    nombre_enfants = models.PositiveIntegerField(default=0, verbose_name="Nombre d'enfants")
    ages_enfants = models.JSONField(default=list, blank=True, verbose_name="Âges des enfants")
    
    # Options et préférences
    options_choisies = models.ManyToManyField(
        OptionVoyage,
        related_name='reservations',
        blank=True,
        verbose_name="Options choisies"
    )
    repas_speciaux = models.TextField(
        blank=True,
        verbose_name="Préférences alimentaires",
        help_text="Ex: végétarien, allergies, etc."
    )
    
    # Informations de paiement et statut
    prix_total = models.DecimalField(max_digits=10, decimal_places=2)
    prix_options = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Prix des options"
    )
    commentaires = models.TextField(blank=True)
    date_reservation = models.DateTimeField(auto_now_add=True)
    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOIX,
        default='en_attente',
        verbose_name="Statut de la réservation"
    )
    raison_refus = models.TextField(
        blank=True,
        verbose_name="Raison du refus",
        help_text="Rempli uniquement si la réservation est refusée"
    )
    date_validation = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de validation/refus"
    )
    agent_validateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reservations_validees',
        verbose_name="Agent validateur"
    )
    rappel_envoye = models.BooleanField(default=False, verbose_name="Rappel envoyé (72h avant)")
    paiement_effectue = models.BooleanField(default=False, verbose_name="Paiement effectué")

    def __str__(self):
        return f"Réservation de {self.prenom} {self.nom} pour {self.voyage.titre}"

    def peut_annuler(self):
        """Vérifie si la réservation peut être annulée"""
        if self.statut in ['annulee', 'refusee']:
            return False
        # Convertir la date de départ en datetime pour la comparaison
        date_depart_datetime = timezone.make_aware(
            timezone.datetime.combine(self.voyage.date_depart, timezone.datetime.min.time())
        )
        # Vérifie si la date de départ est dans plus de 48h
        return date_depart_datetime > timezone.now() + timezone.timedelta(days=2)

    def calculer_prix_total(self):
        """Calcule le prix total incluant les options"""
        prix_base = self.voyage.prix * self.nombre_personnes
        prix_options = sum(option.prix for option in self.options_choisies.all())
        self.prix_options = prix_options
        self.prix_total = prix_base + prix_options
        return self.prix_total

    def annuler(self):
        """Annule la réservation et remet les places disponibles"""
        if self.peut_annuler():
            self.statut = 'annulee'
            self.voyage.places_disponibles += self.nombre_personnes
            self.voyage.save()
            self.save()
            return True
        return False

    def confirmer(self, agent):
        """Confirme la réservation par un agent"""
        if self.statut == 'en_attente':
            self.statut = 'confirmee'
            self.date_validation = timezone.now()
            self.agent_validateur = agent
            self.save()
            return True
        return False

    def refuser(self, agent, raison):
        """Refuse la réservation par un agent"""
        if self.statut == 'en_attente':
            self.statut = 'refusee'
            self.raison_refus = raison
            self.date_validation = timezone.now()
            self.agent_validateur = agent
            # Remettre les places disponibles
            self.voyage.places_disponibles += self.nombre_personnes
            self.voyage.save()
            self.save()
            return True
        return False

    class Meta:
        ordering = ['-date_reservation']
        verbose_name = 'réservation'
        verbose_name_plural = 'réservations'

class VoyageImage(models.Model):
    voyage = models.ForeignKey(Voyage, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='voyages/images/', verbose_name="Image supplémentaire")

    def __str__(self):
        return f"Image pour {self.voyage.titre}"

class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    def __str__(self):
        return f"Notification for {self.user} at {self.created_at}"
