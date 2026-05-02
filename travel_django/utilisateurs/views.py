from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.contrib.auth.views import LoginView
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils.decorators import method_decorator
from .forms import InscriptionForm, ModificationProfilForm, ModificationUtilisateurForm, ModificationUtilisateurAdminForm
from django.utils import timezone
from voyages.models import Reservation
from notifications.models import Notification
from django.urls import reverse
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from .models import Utilisateur
from django.db.models import Q

@method_decorator(ensure_csrf_cookie, name='dispatch')
class ConnexionView(LoginView):
    template_name = 'utilisateurs/connexion.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        next_url = self.request.GET.get('next')
        if next_url:
            return next_url
        messages.success(self.request, 'Connexion réussie !')
        return reverse('voyages:accueil')

    def form_invalid(self, form):
        messages.error(self.request, 'Identifiants invalides. Veuillez réessayer.')
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['next'] = self.request.GET.get('next', '')
        return context

def inscription(request):
    if request.user.is_authenticated:
        return redirect('voyages:accueil')
    
    if request.method == 'POST':
        form = InscriptionForm(request.POST, request.FILES)
        if form.is_valid():
            utilisateur = form.save()
            login(request, utilisateur)
            messages.success(request, 'Inscription réussie !')
            return redirect('voyages:accueil')
    else:
        form = InscriptionForm()
    
    return render(request, 'utilisateurs/inscription.html', {
        'form': form
    })

@login_required
def profil(request):
    if request.method == 'POST':
        form = ModificationUtilisateurForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Votre profil a été mis à jour avec succès.")
            return redirect('utilisateurs:profil')
    else:
        form = ModificationUtilisateurForm(instance=request.user)
    
    context = {
        'form': form,
        'reservations': request.user.reservation_set.all().order_by('-date_reservation')[:5],
        'user': request.user
    }
    return render(request, 'utilisateurs/profil.html', context)

@login_required
def modifier_profil(request):
    if request.method == 'POST':
        form = ModificationProfilForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Votre profil a été modifié avec succès.")
            return redirect('utilisateurs:profil')
    else:
        form = ModificationProfilForm(instance=request.user)
    
    return render(request, 'utilisateurs/modifier_profil.html', {
        'form': form
    })

@login_required
def deconnexion(request):
    logout(request)
    messages.success(request, 'Vous avez été déconnecté avec succès.')
    return redirect('voyages:accueil')

@login_required
def dashboard(request):
    # Récupération des réservations de l'utilisateur
    reservations = Reservation.objects.filter(utilisateur=request.user)
    prochains_voyages = reservations.filter(
        voyage__date_depart__gte=timezone.now()
    ).order_by('voyage__date_depart')[:3]
    
    # Compteur de réservations
    reservations_count = reservations.count()
    
    # Points de fidélité (à implémenter selon votre logique)
    points_fidelite = request.user.points_fidelite if hasattr(request.user, 'points_fidelite') else 0
    
    # Notifications non lues
    notifications_non_lues = Notification.objects.filter(
        utilisateur=request.user,
        lu=False
    ).count()
    
    # Activités récentes (combiner réservations et notifications)
    activites_recentes = []
    
    # Ajouter les réservations récentes
    for reservation in reservations.order_by('-date_reservation')[:5]:
        activites_recentes.append({
            'type': 'reservation',
            'icon': 'fas fa-ticket-alt',
            'description': f'Réservation pour {reservation.voyage.nom}',
            'date': reservation.date_reservation
        })
    
    # Ajouter les notifications récentes
    for notification in Notification.objects.filter(utilisateur=request.user).order_by('-date_creation')[:5]:
        activites_recentes.append({
            'type': 'notification',
            'icon': 'fas fa-bell',
            'description': notification.titre,
            'date': notification.date_creation
        })
    
    # Trier les activités par date
    activites_recentes.sort(key=lambda x: x['date'], reverse=True)
    activites_recentes = activites_recentes[:5]  # Limiter à 5 activités
    
    context = {
        'prochains_voyages': prochains_voyages,
        'reservations_count': reservations_count,
        'points_fidelite': points_fidelite,
        'notifications_non_lues': notifications_non_lues,
        'activites_recentes': activites_recentes,
    }
    
    return render(request, 'utilisateurs/dashboard.html', context)

@login_required
def documents(request):
    # Récupérer les réservations avec leurs documents associés
    reservations = Reservation.objects.filter(
        utilisateur=request.user
    ).order_by('-voyage__date_depart')
    
    # Organiser les documents par réservation
    documents_par_reservation = []
    for reservation in reservations:
        documents = {
            'reservation': reservation,
            'documents': [
                {
                    'nom': 'Billet électronique',
                    'icon': 'fas fa-ticket-alt',
                    'disponible': True,
                    'url': reverse('voyages:telecharger_billet', args=[reservation.id])
                },
                {
                    'nom': 'Facture',
                    'icon': 'fas fa-file-invoice',
                    'disponible': reservation.paiement_effectue,
                    'url': reverse('voyages:telecharger_facture', args=[reservation.id]) if reservation.paiement_effectue else None
                },
                {
                    'nom': 'Itinéraire détaillé',
                    'icon': 'fas fa-map-marked-alt',
                    'disponible': True,
                    'url': reverse('voyages:telecharger_itineraire', args=[reservation.id])
                }
            ]
        }
        documents_par_reservation.append(documents)
    
    context = {
        'documents_par_reservation': documents_par_reservation
    }
    
    return render(request, 'utilisateurs/documents.html', context)

@login_required
def historique_reservations(request):
    # Récupération des paramètres de filtrage
    statut = request.GET.get('statut', '')
    periode = request.GET.get('periode', '')
    
    # Requête de base
    reservations = Reservation.objects.filter(utilisateur=request.user)
    
    # Filtre par statut
    if statut:
        reservations = reservations.filter(statut=statut)
    
    # Filtre par période
    now = timezone.now()
    if periode == 'future':
        reservations = reservations.filter(voyage__date_depart__gte=now)
    elif periode == 'passe':
        reservations = reservations.filter(voyage__date_depart__lt=now)
    elif periode == 'mois':
        debut_mois = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        fin_mois = (debut_mois + relativedelta(months=1)) - timedelta(seconds=1)
        reservations = reservations.filter(voyage__date_depart__range=(debut_mois, fin_mois))
    elif periode == 'annee':
        debut_annee = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        fin_annee = debut_annee.replace(month=12, day=31, hour=23, minute=59, second=59)
        reservations = reservations.filter(voyage__date_depart__range=(debut_annee, fin_annee))
    
    # Tri par date de départ
    reservations = reservations.order_by('-voyage__date_depart')
    
    # Pagination
    paginator = Paginator(reservations, 10)  # 10 réservations par page
    page = request.GET.get('page')
    reservations_page = paginator.get_page(page)
    
    context = {
        'reservations': reservations_page,
        'statut': statut,
        'periode': periode,
    }
    
    return render(request, 'utilisateurs/historique_reservations.html', context)

@login_required
def tableau_bord_agent(request):
    if not request.user.est_agent:
        messages.error(request, "Vous n'avez pas accès à cette page.")
        return redirect('utilisateurs:dashboard')
    
    # Récupération des statistiques
    statistiques = request.user.get_statistiques_ventes()
    
    # Récupération des clients actifs (avec au moins une réservation)
    clients = request.user.get_clients()
    clients_actifs = clients.count() if clients else 0
    
    # Récupération des dernières réservations
    dernieres_reservations = Reservation.objects.filter(
        voyage__in=request.user.voyages_geres.all()
    ).select_related(
        'utilisateur', 'voyage'
    ).order_by('-date_reservation')[:5]
    
    context = {
        'statistiques': statistiques,
        'clients_actifs': clients_actifs,
        'dernieres_reservations': dernieres_reservations,
    }
    
    return render(request, 'utilisateurs/tableau_bord_agent.html', context)

def est_administrateur(user):
    return user.is_authenticated and user.est_administrateur

@login_required
@user_passes_test(est_administrateur)
def liste_utilisateurs(request):
    utilisateurs = Utilisateur.objects.all().order_by('-date_joined')
    type_filtre = request.GET.get('type')
    recherche = request.GET.get('recherche')
    
    if type_filtre:
        utilisateurs = utilisateurs.filter(type_utilisateur=type_filtre)
    
    if recherche:
        utilisateurs = utilisateurs.filter(
            Q(username__icontains=recherche) |
            Q(email__icontains=recherche) |
            Q(first_name__icontains=recherche) |
            Q(last_name__icontains=recherche)
        )
    
    paginator = Paginator(utilisateurs, 10)
    page = request.GET.get('page')
    utilisateurs_page = paginator.get_page(page)
    
    return render(request, 'utilisateurs/liste_utilisateurs.html', {
        'utilisateurs': utilisateurs_page,
        'type_filtre': type_filtre,
        'recherche': recherche
    })

@login_required
@user_passes_test(est_administrateur)
def detail_utilisateur(request, user_id):
    utilisateur = get_object_or_404(Utilisateur, id=user_id)
    if request.method == 'POST':
        form = ModificationUtilisateurAdminForm(request.POST, request.FILES, instance=utilisateur)
        if form.is_valid():
            form.save()
            messages.success(request, "L'utilisateur a été modifié avec succès.")
            return redirect('utilisateurs:liste_utilisateurs')
    else:
        form = ModificationUtilisateurAdminForm(instance=utilisateur)
    
    return render(request, 'utilisateurs/detail_utilisateur.html', {
        'form': form,
        'utilisateur': utilisateur
    })

@login_required
@user_passes_test(est_administrateur)
def supprimer_utilisateur(request, user_id):
    utilisateur = get_object_or_404(Utilisateur, id=user_id)
    
    if request.method == 'POST':
        utilisateur.delete()
        messages.success(request, "L'utilisateur a été supprimé avec succès.")
        return redirect('utilisateurs:liste_utilisateurs')
    
    return render(request, 'utilisateurs/confirmer_suppression.html', {
        'utilisateur': utilisateur
    })

@login_required
@user_passes_test(est_administrateur)
def changer_type_utilisateur(request, user_id):
    utilisateur = get_object_or_404(Utilisateur, id=user_id)
    
    if request.method == 'POST':
        nouveau_type = request.POST.get('type_utilisateur')
        if nouveau_type in dict(Utilisateur.TYPE_UTILISATEUR_CHOICES):
            utilisateur.type_utilisateur = nouveau_type
            utilisateur.save()
            messages.success(request, f"Le type d'utilisateur a été changé en {nouveau_type}.")
        else:
            messages.error(request, "Type d'utilisateur invalide.")
        
        return redirect('utilisateurs:detail_utilisateur', user_id=user_id)
    
    return redirect('utilisateurs:detail_utilisateur', user_id=user_id)

def est_admin(user):
    return user.is_authenticated and user.type_utilisateur == 'admin'

@login_required
@user_passes_test(est_admin)
def gestion_utilisateurs(request):
    """Vue pour la gestion des utilisateurs par l'administrateur"""
    # Récupération des paramètres de filtrage et tri
    type_filtre = request.GET.get('type', '')
    recherche = request.GET.get('recherche', '')
    tri = request.GET.get('tri', '-date_joined')

    # Filtrage des utilisateurs
    utilisateurs = Utilisateur.objects.all()
    if type_filtre:
        utilisateurs = utilisateurs.filter(type_utilisateur=type_filtre)
    if recherche:
        utilisateurs = utilisateurs.filter(
            Q(email__icontains=recherche) |
            Q(username__icontains=recherche) |
            Q(first_name__icontains=recherche) |
            Q(last_name__icontains=recherche)
        )

    # Tri des utilisateurs
    utilisateurs = utilisateurs.order_by(tri)

    # Pagination
    paginator = Paginator(utilisateurs, 20)
    page = request.GET.get('page')
    utilisateurs_page = paginator.get_page(page)

    context = {
        'utilisateurs': utilisateurs_page,
        'type_filtre': type_filtre,
        'recherche': recherche,
        'tri': tri
    }
    return render(request, 'utilisateurs/gestion_utilisateurs.html', context)

@login_required
@user_passes_test(est_admin)
def modifier_utilisateur(request, user_id):
    """Vue pour modifier un utilisateur"""
    utilisateur = get_object_or_404(Utilisateur, id=user_id)
    if request.method == 'POST':
        form = ModificationUtilisateurForm(request.POST, request.FILES, instance=utilisateur)
        if form.is_valid():
            form.save()
            messages.success(request, 'Utilisateur modifié avec succès !')
            return redirect('utilisateurs:gestion_utilisateurs')
    else:
        form = ModificationUtilisateurForm(instance=utilisateur)
    
    return render(request, 'utilisateurs/modifier_utilisateur.html', {
        'form': form,
        'utilisateur': utilisateur
    })

@login_required
@user_passes_test(est_admin)
def modifier_type_utilisateur(request, user_id):
    """Vue pour modifier le type d'un utilisateur"""
    utilisateur = get_object_or_404(Utilisateur, id=user_id)
    if request.method == 'POST':
        nouveau_type = request.POST.get('type_utilisateur')
        if nouveau_type in [choice[0] for choice in Utilisateur.TypeUtilisateur.choices]:
            utilisateur.type_utilisateur = nouveau_type
            utilisateur.save()
            messages.success(request, 'Type d\'utilisateur modifié avec succès !')
    return redirect('utilisateurs:gestion_utilisateurs')

@login_required
@user_passes_test(est_admin)
def desactiver_utilisateur(request, user_id):
    """Vue pour désactiver un utilisateur"""
    utilisateur = get_object_or_404(Utilisateur, id=user_id)
    if request.method == 'POST':
        utilisateur.is_active = not utilisateur.is_active
        utilisateur.save()
        status = 'activé' if utilisateur.is_active else 'désactivé'
        messages.success(request, f'Utilisateur {status} avec succès !')
    return redirect('utilisateurs:gestion_utilisateurs')

@login_required
@user_passes_test(est_admin)
def activer_utilisateur(request, user_id):
    """Vue pour activer un utilisateur"""
    utilisateur = get_object_or_404(Utilisateur, id=user_id)
    if request.method == 'POST':
        utilisateur.is_active = True
        utilisateur.save()
        messages.success(request, f"L'utilisateur {utilisateur.get_full_name()} a été activé.")
