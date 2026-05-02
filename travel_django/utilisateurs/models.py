from django.contrib.auth.models import AbstractUser, Group, Permission
from django.db import models
from django.utils.translation import gettext_lazy as _

class Utilisateur(AbstractUser):
    class TypeUtilisateur(models.TextChoices):
        STANDARD = 'standard', _('Standard')
        AGENT = 'agent', _('Agent de Voyage')
        ADMIN = 'admin', _('Administrateur')

    email = models.EmailField(_('adresse email'), unique=True)
    type_utilisateur = models.CharField(
        max_length=10,
        choices=TypeUtilisateur.choices,
        default=TypeUtilisateur.STANDARD
    )
    photo_profil = models.ImageField(
        upload_to='profils/',
        null=True,
        blank=True
    )
    numero_telephone = models.CharField(
        max_length=15,
        blank=True
    )
    date_naissance = models.DateField(
        null=True,
        blank=True
    )
    adresse = models.TextField(
        blank=True
    )
    points_fidelite = models.IntegerField(
        default=0
    )
    date_derniere_connexion = models.DateTimeField(
        null=True,
        blank=True
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)

        if is_new:
            if self.type_utilisateur == self.TypeUtilisateur.AGENT:
                self.groups.add(Group.objects.get_or_create(name='Agents')[0])
                # Permissions pour les agents
                agent_permissions = [
                    'add_voyage', 'change_voyage', 'view_voyage',
                    'add_reservation', 'change_reservation', 'view_reservation',
                    'view_utilisateur',
                    'add_notification', 'change_notification', 'view_notification'
                ]
                for perm_codename in agent_permissions:
                    app_label = perm_codename.split('_')[1]
                    self.user_permissions.add(
                        Permission.objects.get(
                            codename=perm_codename,
                            content_type__app_label=app_label
                        )
                    )

    @property
    def est_agent(self):
        return self.type_utilisateur == self.TypeUtilisateur.AGENT

    @property
    def est_client(self):
        return self.type_utilisateur == self.TypeUtilisateur.STANDARD

    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}"

    def get_clients(self):
        """Retourne la liste des clients associés à l'agent."""
        if not self.est_agent:
            return None
        from voyages.models import Reservation
        return Utilisateur.objects.filter(
            reservation__in=Reservation.objects.filter(
                voyage__in=self.voyages_geres.all()
            )
        ).distinct()

    def get_statistiques_ventes(self):
        """Retourne les statistiques de ventes pour l'agent."""
        if not self.est_agent:
            return None
        from voyages.models import Reservation
        from django.db.models import Count, Sum
        return {
            'total_reservations': Reservation.objects.filter(
                voyage__in=self.voyages_geres.all()
            ).count(),
            'total_ventes': Reservation.objects.filter(
                voyage__in=self.voyages_geres.all(),
                statut='confirme'
            ).aggregate(total=Sum('prix_total'))['total'] or 0,
            'voyages_populaires': self.voyages_geres.annotate(
                total_reservations=Count('reservation')
            ).order_by('-total_reservations')[:5]
        }

    class Meta:
        verbose_name = _('utilisateur')
        verbose_name_plural = _('utilisateurs')
        permissions = [
            ("peut_gerer_voyages", "Peut gérer les voyages"),
            ("peut_gerer_reservations", "Peut gérer les réservations"),
            ("peut_voir_statistiques", "Peut voir les statistiques"),
        ]
