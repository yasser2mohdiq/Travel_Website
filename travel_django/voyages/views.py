from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, FormView, View
from django.urls import reverse_lazy
from django.contrib import messages
from django.db.models import Q, F
from .models import Voyage, CategorieVoyage, OptionVoyage, Reservation
from notifications.models import Notification
from django.utils import timezone
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from django.core.paginator import Paginator
from django.http import HttpResponse
from .forms import (
    VoyageForm, 
    OptionVoyageForm, 
    ItineraireFormSetFactory, 
    ReservationForm,
    OptionVoyageFormSet
)
from .utils import envoyer_email_confirmation_reservation
from django.core.mail import send_mail
from django.conf import settings
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_http_methods
import random

class AccueilView(ListView):
    model = Voyage
    template_name = 'voyages/accueil.html'
    context_object_name = 'voyages'
    paginate_by = 12

    def get_queryset(self):
        queryset = super().get_queryset()
        destination = self.request.GET.get('destination')
        date_depart = self.request.GET.get('date_depart')
        prix_max = self.request.GET.get('prix_max')
        categorie = self.request.GET.get('categorie')

        print(f"Search parameters - Destination: {destination}, Date: {date_depart}, Prix max: {prix_max}, Catégorie: {categorie}")

        if destination:
            queryset = queryset.filter(destination__icontains=destination)
            print(f"Filtered queryset count: {queryset.count()}")
        if date_depart:
            queryset = queryset.filter(date_depart__gte=date_depart)
        if prix_max:
            queryset = queryset.filter(prix__lte=prix_max)
        if categorie:
            queryset = queryset.filter(categories__nom=categorie)

        final_queryset = queryset.filter(places_disponibles__gt=0)
        print(f"Final queryset count: {final_queryset.count()}")
        return final_queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = CategorieVoyage.objects.all().order_by('nom')
        # Add 3 random voyages
        all_voyages = list(Voyage.objects.filter(places_disponibles__gt=0))
        context['random_voyages'] = random.sample(all_voyages, min(3, len(all_voyages))) if all_voyages else []
        return context

class DetailVoyageView(DetailView):
    model = Voyage
    template_name = 'voyages/detail_voyage.html'
    context_object_name = 'voyage'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['options'] = self.object.options.all()
        if self.request.user.is_authenticated:
            context['reservations_utilisateur'] = self.object.reservation_set.filter(
                utilisateur=self.request.user
            )
        return context

class EstAgent(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.type_utilisateur == 'agent'

@method_decorator(csrf_protect, name='dispatch')
@method_decorator(ensure_csrf_cookie, name='dispatch')
class CreerVoyageView(LoginRequiredMixin, EstAgent, FormView):
    form_class = VoyageForm
    template_name = 'voyages/creer_voyage.html'
    success_url = reverse_lazy('voyages:accueil')

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        return response

    def post(self, request, *args, **kwargs):
        if not request.POST.get('csrfmiddlewaretoken'):
            messages.error(request, 'Token CSRF manquant.')
            return self.form_invalid(self.get_form())
        return super().post(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context['option_formset'] = OptionVoyageFormSet(
                self.request.POST,
                self.request.FILES,
                prefix='option'
            )
            context['itineraire_formset'] = ItineraireFormSetFactory(
                self.request.POST,
                prefix='itineraire'
            )
        else:
            context['option_formset'] = OptionVoyageFormSet(prefix='option')
            context['itineraire_formset'] = ItineraireFormSetFactory(prefix='itineraire')
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        option_formset = context['option_formset']
        itineraire_formset = context['itineraire_formset']

        try:
            # Valider le formset de l'itinéraire
            if not itineraire_formset.is_valid():
                for error in itineraire_formset.non_form_errors():
                    messages.error(self.request, error)
                for form in itineraire_formset:
                    for field, errors in form.errors.items():
                        for error in errors:
                            messages.error(self.request, f"Erreur dans l'itinéraire - {field}: {error}")
                return self.form_invalid(form)

            # Valider le formset des options
            if not option_formset.is_valid():
                for error in option_formset.non_form_errors():
                    messages.error(self.request, error)
                for form in option_formset:
                    for field, errors in form.errors.items():
                        for error in errors:
                            messages.error(self.request, f"Erreur dans les options - {field}: {error}")
                return self.form_invalid(form)

            # Si tout est valide, sauvegarder
            with transaction.atomic():
                # Sauvegarder le voyage
                voyage = form.save(commit=False)
                voyage.agent = self.request.user
                voyage.save()
                form.save_m2m()  # Pour sauvegarder les relations ManyToMany (catégories)
                
                # Sauvegarder les options
                option_formset.instance = voyage
                option_formset.save()
                
                # Sauvegarder l'itinéraire
                itineraire_formset.instance = voyage
                itineraire_formset.save()
                
                messages.success(self.request, 'Voyage créé avec succès !')
                return redirect(self.get_success_url())

        except Exception as e:
            messages.error(self.request, f'Une erreur est survenue : {str(e)}')
            return self.form_invalid(form)

    def form_invalid(self, form):
        return super().form_invalid(form)

class ModifierVoyageView(LoginRequiredMixin, EstAgent, UpdateView):
    model = Voyage
    form_class = VoyageForm
    template_name = 'voyages/modifier_voyage.html'
    success_url = reverse_lazy('voyages:accueil')

    def test_func(self):
        voyage = self.get_object()
        return super().test_func() and voyage.agent == self.request.user

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context['option_formset'] = OptionVoyageFormSet(
                self.request.POST,
                instance=self.object,
                prefix='option'
            )
            context['itineraire_formset'] = ItineraireFormSetFactory(
                self.request.POST,
                instance=self.object,
                prefix='itineraire'
            )
        else:
            context['option_formset'] = OptionVoyageFormSet(
                instance=self.object,
                prefix='option'
            )
            context['itineraire_formset'] = ItineraireFormSetFactory(
                instance=self.object,
                prefix='itineraire'
            )
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        option_formset = context['option_formset']
        itineraire_formset = context['itineraire_formset']

        try:
            # Valider le formset de l'itinéraire
            if not itineraire_formset.is_valid():
                for error in itineraire_formset.non_form_errors():
                    messages.error(self.request, error)
                for form in itineraire_formset:
                    for field, errors in form.errors.items():
                        for error in errors:
                            messages.error(self.request, f"Erreur dans l'itinéraire - {field}: {error}")
                return self.form_invalid(form)

            # Valider le formset des options
            if not option_formset.is_valid():
                for error in option_formset.non_form_errors():
                    messages.error(self.request, error)
                for form in option_formset:
                    for field, errors in form.errors.items():
                        for error in errors:
                            messages.error(self.request, f"Erreur dans les options - {field}: {error}")
                return self.form_invalid(form)

            # Si tout est valide, sauvegarder
            with transaction.atomic():
                # Sauvegarder le voyage
                voyage = form.save(commit=False)
                voyage.save()
                form.save_m2m()  # Important pour sauvegarder les relations ManyToMany (catégories)
                
                # Sauvegarder les options
                option_formset.instance = voyage
                option_formset.save()
                
                # Sauvegarder l'itinéraire
                itineraire_formset.instance = voyage
                itineraire_formset.save()
                
                messages.success(self.request, 'Voyage modifié avec succès !')
                return redirect(self.get_success_url())

        except Exception as e:
            messages.error(self.request, f'Une erreur est survenue : {str(e)}')
            return self.form_invalid(form)

class SupprimerVoyageView(LoginRequiredMixin, EstAgent, DeleteView):
    model = Voyage
    template_name = 'voyages/supprimer_voyage.html'
    success_url = reverse_lazy('voyages:accueil')

    def test_func(self):
        voyage = self.get_object()
        return super().test_func() and voyage.agent == self.request.user

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Voyage supprimé avec succès !')
        return super().delete(request, *args, **kwargs)

@method_decorator(ensure_csrf_cookie, name='dispatch')
class ReserverVoyageView(LoginRequiredMixin, CreateView):
    model = Reservation
    form_class = ReservationForm
    template_name = 'voyages/reserver_voyage.html'
    success_url = reverse_lazy('voyages:mes_reservations')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['voyage'] = get_object_or_404(Voyage, pk=self.kwargs['pk'])
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        voyage = get_object_or_404(Voyage, pk=self.kwargs['pk'])
        context['voyage'] = voyage
        return context

    def form_valid(self, form):
        voyage = get_object_or_404(Voyage, pk=self.kwargs['pk'])
        if voyage.places_disponibles < form.cleaned_data['nombre_adultes'] + form.cleaned_data['nombre_enfants']:
            messages.error(self.request, 'Désolé, il n\'y a pas assez de places disponibles.')
            return self.form_invalid(form)

        # Associer l'utilisateur et le voyage
        form.instance.voyage = voyage
        form.instance.utilisateur = self.request.user

        # Définir le nombre total de personnes
        form.instance.nombre_personnes = form.cleaned_data['nombre_adultes'] + form.cleaned_data['nombre_enfants']

        # Pré-remplir les informations personnelles depuis le profil utilisateur
        if not form.instance.nom:
            form.instance.nom = self.request.user.last_name
        if not form.instance.prenom:
            form.instance.prenom = self.request.user.first_name
        if not form.instance.email:
            form.instance.email = self.request.user.email

        # Calculer le prix total initial (sans les options)
        form.instance.prix_total = voyage.prix * form.instance.nombre_personnes
        form.instance.prix_options = 0

        # Mise à jour des places disponibles
        voyage.places_disponibles -= form.instance.nombre_personnes
        voyage.save()

        # Sauvegarde initiale de la réservation
        self.object = form.save()
        
        # Mettre à jour le prix total avec les options
        self.object.calculer_prix_total()
        self.object.save()

        # Envoi de l'email de confirmation
        try:
            envoyer_email_confirmation_reservation(self.object)
        except Exception as e:
            pass  # On ignore l'erreur côté utilisateur

        # Notify the agent
        from voyages.utils import create_notification
        agent = voyage.agent
        if agent:
            reservation_url = f"/voyages/gerer-reservations/"  # You can use reverse if you want a more dynamic link
            create_notification(
                agent,
                f"Nouvelle réservation pour '{voyage.titre}' par {self.request.user.get_full_name() or self.request.user.username}.",
                link=reservation_url
            )

        messages.success(
            self.request,
            'Réservation effectuée avec succès !'
        )
        return redirect(self.get_success_url())

@login_required
def mes_reservations(request):
    reservations = Reservation.objects.filter(utilisateur=request.user).order_by('-date_reservation')
    return render(request, 'voyages/mes_reservations.html', {
        'reservations': reservations
    })

@login_required
def detail_reservation(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk, utilisateur=request.user)
    return render(request, 'voyages/detail_reservation.html', {
        'reservation': reservation
    })

@login_required
def annuler_reservation(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk, utilisateur=request.user)
    
    if request.method == 'POST':
        if reservation.peut_annuler():
            if reservation.annuler():
                messages.success(request, 'Votre réservation a été annulée avec succès.')
                try:
                    send_mail(
                        'Confirmation d\'annulation de votre réservation',
                        f'Votre réservation pour le voyage "{reservation.voyage.nom}" a été annulée avec succès.',
                        settings.DEFAULT_FROM_EMAIL,
                        [request.user.email],
                        fail_silently=True,
                    )
                except:
                    pass
            else:
                messages.error(request, 'Impossible d\'annuler cette réservation.')
        else:
            messages.error(request, 'Cette réservation ne peut plus être annulée (délai dépassé ou déjà annulée).')
        return redirect('voyages:mes_reservations')
    
    return render(request, 'voyages/confirmer_annulation.html', {
        'reservation': reservation
    })

def est_agent(user):
    return user.is_authenticated and user.type_utilisateur == 'agent'

@login_required
@user_passes_test(est_agent)
def liste_voyages(request):
    voyages = Voyage.objects.all().order_by('-date_creation')
    paginator = Paginator(voyages, 10)
    page = request.GET.get('page')
    voyages_page = paginator.get_page(page)
    
    return render(request, 'voyages/liste_voyages.html', {
        'voyages': voyages_page,
    })

@login_required
@user_passes_test(est_agent)
def detail_voyage(request, voyage_id):
    voyage = get_object_or_404(Voyage, id=voyage_id)
    return render(request, 'voyages/detail_voyage.html', {
        'voyage': voyage,
    })

@login_required
@user_passes_test(est_agent)
@transaction.atomic
def creer_voyage(request):
    if request.method == 'POST':
        form_voyage = VoyageForm(request.POST, request.FILES)
        formset_itineraire = ItineraireFormSetFactory(request.POST, prefix='itineraire')
        
        if form_voyage.is_valid() and formset_itineraire.is_valid():
            voyage = form_voyage.save()
            formset_itineraire.instance = voyage
            formset_itineraire.save()
            
            messages.success(request, "Le voyage a été créé avec succès.")
            return redirect('voyages:detail_voyage', voyage_id=voyage.id)
    else:
        form_voyage = VoyageForm()
        formset_itineraire = ItineraireFormSetFactory(prefix='itineraire')
    
    return render(request, 'voyages/formulaire_voyage.html', {
        'form_voyage': form_voyage,
        'formset_itineraire': formset_itineraire,
        'titre': 'Créer un nouveau voyage',
    })

@login_required
@user_passes_test(est_agent)
@transaction.atomic
def modifier_voyage(request, voyage_id):
    voyage = get_object_or_404(Voyage, id=voyage_id)
    
    if request.method == 'POST':
        form_voyage = VoyageForm(request.POST, request.FILES, instance=voyage)
        formset_itineraire = ItineraireFormSetFactory(
            request.POST,
            instance=voyage,
            prefix='itineraire'
        )
        formset_options = OptionVoyageFormSet(
            request.POST,
            instance=voyage,
            prefix='option'
        )
        
        if form_voyage.is_valid() and formset_itineraire.is_valid() and formset_options.is_valid():
            voyage = form_voyage.save()
            formset_itineraire.save()
            formset_options.save()
            
            messages.success(request, "Le voyage a été modifié avec succès.")
            return redirect('voyages:detail_voyage', voyage_id=voyage.id)
    else:
        form_voyage = VoyageForm(instance=voyage)
        formset_itineraire = ItineraireFormSetFactory(
            instance=voyage,
            prefix='itineraire'
        )
        formset_options = OptionVoyageFormSet(
            instance=voyage,
            prefix='option'
        )
    
    return render(request, 'voyages/formulaire_voyage.html', {
        'form_voyage': form_voyage,
        'formset_itineraire': formset_itineraire,
        'formset_options': formset_options,
        'titre': 'Modifier le voyage',
        'voyage': voyage,
    })

@login_required
@user_passes_test(est_agent)
def supprimer_voyage(request, voyage_id):
    voyage = get_object_or_404(Voyage, id=voyage_id)
    
    if request.method == 'POST':
        voyage.delete()
        messages.success(request, "Le voyage a été supprimé avec succès.")
        return redirect('voyages:liste_voyages')
    
    return render(request, 'voyages/confirmer_suppression.html', {
        'voyage': voyage,
    })

@login_required
@user_passes_test(est_agent)
def gerer_options(request, voyage_id):
    voyage = get_object_or_404(Voyage, id=voyage_id)
    
    if request.method == 'POST':
        form = OptionVoyageForm(request.POST)
        if form.is_valid():
            option = form.save(commit=False)
            option.voyage = voyage
            option.save()
            messages.success(request, "L'option a été ajoutée avec succès.")
            return redirect('voyages:gerer_options', voyage_id=voyage.id)
    else:
        form = OptionVoyageForm()
    
    options = voyage.options.all()
    return render(request, 'voyages/gerer_options.html', {
        'voyage': voyage,
        'form': form,
        'options': options,
    })

@login_required
@user_passes_test(est_agent)
def supprimer_option(request, voyage_id, option_id):
    voyage = get_object_or_404(Voyage, id=voyage_id)
    option = get_object_or_404(OptionVoyage, id=option_id, voyage=voyage)
    
    if request.method == 'POST':
        option.delete()
        messages.success(request, "L'option a été supprimée avec succès.")
    
    return redirect('voyages:gerer_options', voyage_id=voyage.id)

@login_required
def gerer_reservations(request):
    if not request.user.est_agent:
        return redirect('voyages:accueil')
    
    # Only reservations for voyages managed by this agent
    reservations = Reservation.objects.filter(voyage__agent=request.user)
    print("Agent:", request.user.email, "ID:", request.user.id)
    print("Voyages managed by this agent:", list(Voyage.objects.filter(agent=request.user).values_list('id', 'titre')))
    print("Reservations found:", list(reservations.values_list('id', 'voyage__titre', 'statut')))
    
    en_attente = reservations.filter(statut='en_attente').order_by('-date_reservation')
    confirmees = reservations.filter(statut='confirmee').order_by('-date_reservation')
    refusees = reservations.filter(statut='refusee').order_by('-date_reservation')
    annulees = reservations.filter(statut='annulee').order_by('-date_reservation')
    
    return render(request, 'voyages/gerer_reservations.html', {
        'en_attente': en_attente,
        'confirmees': confirmees,
        'refusees': refusees,
        'annulees': annulees,
    })

@login_required
@user_passes_test(est_agent)
def valider_reservation(request, pk):
    """Vue pour confirmer ou refuser une réservation"""
    reservation = get_object_or_404(Reservation, pk=pk)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'confirmer':
            if reservation.confirmer(request.user):
                messages.success(request, 'La réservation a été confirmée avec succès.')
                # Envoyer un email de confirmation au client
                try:
                    send_mail(
                        'Votre réservation a été confirmée',
                        f'Votre réservation pour le voyage "{reservation.voyage.titre}" a été confirmée.',
                        settings.DEFAULT_FROM_EMAIL,
                        [reservation.utilisateur.email],
                        fail_silently=True,
                    )
                except:
                    pass
            else:
                messages.error(request, 'Impossible de confirmer cette réservation.')
        
        elif action == 'refuser':
            raison = request.POST.get('raison')
            if not raison:
                messages.error(request, 'Vous devez fournir une raison pour le refus.')
            elif reservation.refuser(request.user, raison):
                messages.success(request, 'La réservation a été refusée.')
                # Envoyer un email d'information au client
                try:
                    send_mail(
                        'Votre réservation a été refusée',
                        f'Votre réservation pour le voyage "{reservation.voyage.titre}" a été refusée.\n\nRaison : {raison}',
                        settings.DEFAULT_FROM_EMAIL,
                        [reservation.utilisateur.email],
                        fail_silently=True,
                    )
                except:
                    pass
            else:
                messages.error(request, 'Impossible de refuser cette réservation.')
        
        return redirect('voyages:gerer_reservations')
    
    return render(request, 'voyages/valider_reservation.html', {
        'reservation': reservation
    })

class VoyageListView(ListView):
    model = Voyage
    template_name = 'voyages/liste_voyages.html'
    context_object_name = 'voyages'
    # paginate_by = 10  # Pagination removed to show all voyages

    def get_queryset(self):
        queryset = super().get_queryset()
        search = self.request.GET.get('search')
        sort = self.request.GET.get('sort')

        if search:
            queryset = queryset.filter(titre__icontains=search)
        if sort == 'prix_asc':
            queryset = queryset.order_by('prix')
        elif sort == 'prix_desc':
            queryset = queryset.order_by('-prix')

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = CategorieVoyage.objects.all().order_by('nom')
        return context

class VoyageDetailView(DetailView):
    model = Voyage
    template_name = 'voyages/detail_voyage.html'
    context_object_name = 'voyage'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        voyage = self.object
        if voyage.date_depart and voyage.date_retour:
            duration = (voyage.date_retour - voyage.date_depart).days + 1
        else:
            duration = None
        context['duration_in_days'] = duration
        return context

class VoyageCreateView(LoginRequiredMixin, CreateView):
    model = Voyage
    template_name = 'voyages/formulaire_voyage.html'
    fields = ['titre', 'description', 'lieu_depart', 'destination', 'date_depart', 'date_retour', 'prix', 'places_disponibles', 'image', 'categories']
    success_url = reverse_lazy('voyages:liste_voyages')

class VoyageUpdateView(LoginRequiredMixin, UpdateView):
    model = Voyage
    template_name = 'voyages/formulaire_voyage.html'
    fields = ['titre', 'description', 'lieu_depart', 'destination', 'date_depart', 'date_retour', 'prix', 'places_disponibles', 'image', 'categories']
    success_url = reverse_lazy('voyages:liste_voyages')

class VoyageDeleteView(LoginRequiredMixin, DeleteView):
    model = Voyage
    template_name = 'voyages/supprimer_voyage.html'
    success_url = reverse_lazy('voyages:liste_voyages')

def notifications_context(request):
    if request.user.is_authenticated:
        from .models import Notification
        notifications = Notification.objects.filter(user=request.user, read=False).order_by('-created_at')
        return {'user_notifications': notifications}
    return {}

@login_required
def mark_all_notifications_read(request):
    from .models import Notification
    Notification.objects.filter(user=request.user, read=False).update(read=True)
    return redirect(request.META.get('HTTP_REFERER', 'voyages:accueil'))

def is_admin(user):
    return user.is_authenticated and getattr(user, 'type_utilisateur', None) == 'admin'

@user_passes_test(is_admin)
def admin_dashboard(request):
    from utilisateurs.models import Utilisateur
    voyages = Voyage.objects.all()
    reservations = Reservation.objects.all()
    users = Utilisateur.objects.all()
    
    # Get counts for the stats cards
    stats = {
        'total_voyages': voyages.count(),
        'confirmed_reservations': Reservation.objects.filter(statut='confirmee').count(),
        'total_users': users.count(),
        'pending_reservations': Reservation.objects.filter(statut='en_attente').count(),
    }
    
    return render(request, 'voyages/admin_dashboard.html', {
        'voyages': voyages,
        'reservations': reservations,
        'users': users,
        'stats': stats,
    })

@user_passes_test(is_admin)
def change_user_type(request):
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        new_type = request.POST.get('user_type')
        
        try:
            user = Utilisateur.objects.get(id=user_id)
            user.type_utilisateur = new_type
            user.save()
            messages.success(request, f"Le type d'utilisateur de {user.email} a été modifié avec succès.")
        except Utilisateur.DoesNotExist:
            messages.error(request, "Utilisateur non trouvé.")
        except Exception as e:
            messages.error(request, f"Une erreur est survenue : {str(e)}")
    
    return redirect('voyages:admin_dashboard')

@user_passes_test(is_admin)
def admin_reports(request):
    from django.db.models import Sum, Count
    from django.db.models.functions import TruncMonth
    from datetime import datetime, timedelta

    # Basic stats
    total_sales = Reservation.objects.filter(statut='confirmee').aggregate(Sum('prix_total'))['prix_total__sum'] or 0
    total_reservations = Reservation.objects.count()
    confirmed_reservations = Reservation.objects.filter(statut='confirmee').count()
    pending_reservations = Reservation.objects.filter(statut='en_attente').count()

    # Reservations per voyage (no occupation rate)
    reservations_per_voyage = Voyage.objects.annotate(
        count=Count('reservation'),
        total_sales=Sum('reservation__prix_total'),
    ).values('titre', 'count', 'total_sales', 'places_disponibles')

    # Monthly statistics
    monthly_stats = Reservation.objects.annotate(
        month=TruncMonth('date_reservation')
    ).values('month').annotate(
        total_reservations=Count('id'),
        total_sales=Sum('prix_total'),
        confirmed_reservations=Count('id', filter=Q(statut='confirmee')),
        pending_reservations=Count('id', filter=Q(statut='en_attente'))
    ).order_by('-month')[:12]  # Last 12 months

    # Top destinations
    top_destinations = Voyage.objects.values('destination').annotate(
        voyage_count=Count('id'),
        reservation_count=Count('reservation'),
        total_sales=Sum('reservation__prix_total')
    ).order_by('-total_sales')[:10]

    return render(request, 'voyages/admin_reports.html', {
        'total_sales': total_sales,
        'total_reservations': total_reservations,
        'confirmed_reservations': confirmed_reservations,
        'pending_reservations': pending_reservations,
        'reservations_per_voyage': reservations_per_voyage,
        'monthly_stats': monthly_stats,
        'top_destinations': top_destinations,
    })

@login_required
def payer_reservation(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk, utilisateur=request.user)
    if reservation.statut != 'confirmee' or reservation.paiement_effectue:
        messages.error(request, "Vous ne pouvez pas payer cette réservation.")
        return redirect('voyages:mes_reservations')

    if request.method == 'POST':
        # Simulate payment success
        reservation.paiement_effectue = True
        reservation.save()
        messages.success(request, "Paiement effectué avec succès !")
        # Optionally: notify agent/admin here
        return render(request, 'voyages/paiement_confirmation.html', {'reservation': reservation})

    return render(request, 'voyages/paiement.html', {'reservation': reservation})
