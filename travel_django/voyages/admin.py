from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from .models import Voyage, CategorieVoyage, OptionVoyage, Itineraire, Reservation, VoyageImage, Notification
from django.urls import path, reverse
from django.shortcuts import redirect, get_object_or_404
from django.contrib import messages

@admin.register(CategorieVoyage)
class CategorieVoyageAdmin(admin.ModelAdmin):
    list_display = ('nom', 'description', 'nombre_voyages')
    search_fields = ('nom', 'description')
    
    def nombre_voyages(self, obj):
        return obj.voyages.count()
    nombre_voyages.short_description = 'Nombre de voyages'

@admin.register(OptionVoyage)
class OptionVoyageAdmin(admin.ModelAdmin):
    list_display = ('nom', 'voyage', 'prix', 'description')
    list_filter = ('voyage',)
    search_fields = ('nom', 'description')
    list_editable = ('prix',)

class OptionVoyageInline(admin.TabularInline):
    model = OptionVoyage
    extra = 1
    fields = ('nom', 'description', 'prix')
    verbose_name = "Option du voyage"
    verbose_name_plural = "Options du voyage"

class ItineraireInline(admin.TabularInline):
    model = Itineraire
    extra = 1
    fields = ('jour', 'nom', 'description')
    ordering = ('jour',)

class VoyageImageInline(admin.TabularInline):
    model = VoyageImage
    extra = 1

@admin.register(Voyage)
class VoyageAdmin(admin.ModelAdmin):
    list_display = ('titre', 'destination', 'date_depart', 'date_retour', 
                   'prix', 'places_disponibles', 'afficher_image')
    list_filter = ('date_depart', 'destination', 'categories')
    search_fields = ('titre', 'description', 'destination')
    readonly_fields = ('date_creation', 'date_modification')
    inlines = [VoyageImageInline, OptionVoyageInline, ItineraireInline]
    
    fieldsets = (
        ('Informations principales', {
            'fields': ('titre', 'description', 'agent', 'image', 'categories')
        }),
        ('Dates et lieux', {
            'fields': ('lieu_depart', 'destination', 'date_depart', 'date_retour')
        }),
        ('Tarification et disponibilité', {
            'fields': ('prix', 'places_disponibles')
        }),
        ('Métadonnées', {
            'fields': ('date_creation', 'date_modification'),
            'classes': ('collapse',)
        })
    )

    def save_model(self, request, obj, form, change):
        if not change:  # Si c'est une nouvelle création
            obj.agent = request.user
        super().save_model(request, obj, form, change)
    
    def afficher_image(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="width: 50px; height: 50px; object-fit: cover;"/>', 
                             obj.image.url)
        return "Aucune image"
    afficher_image.short_description = 'Image'

    class Media:
        js = ('admin/js/jquery.init.js',)

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('id', 'voyage', 'utilisateur', 'nombre_personnes', 'prix_total', 'statut', 'date_reservation', 'actions_html')
    list_filter = ('statut', 'date_reservation', 'voyage')
    search_fields = ('utilisateur__email', 'voyage__titre', 'nom', 'prenom', 'email')
    readonly_fields = ('prix_total', 'date_reservation', 'prix_options')
    
    fieldsets = (
        ('Informations personnelles', {
            'fields': ('utilisateur', 'nom', 'prenom', 'email', 'telephone')
        }),
        ('Détails de la réservation', {
            'fields': ('voyage', 'nombre_adultes', 'nombre_enfants', 'nombre_personnes')
        }),
        ('Options et préférences', {
            'fields': ('options_choisies', 'repas_speciaux', 'commentaires')
        }),
        ('Statut et validation', {
            'fields': ('statut', 'agent_validateur', 'date_validation', 'raison_refus')
        }),
        ('Informations de paiement', {
            'fields': ('prix_total', 'prix_options'),
            'classes': ('collapse',)
        }),
    )

    def confirmer_reservations(self, request, queryset):
        for reservation in queryset.filter(statut='en_attente'):
            reservation.confirmer(request.user)
        self.message_user(request, f"{queryset.count()} réservation(s) confirmée(s) avec succès.")
    confirmer_reservations.short_description = "Confirmer les réservations sélectionnées"

    def refuser_reservations(self, request, queryset):
        for reservation in queryset.filter(statut='en_attente'):
            reservation.refuser(request.user, "Refusé via l'interface d'administration")
        self.message_user(request, f"{queryset.count()} réservation(s) refusée(s).")
    refuser_reservations.short_description = "Refuser les réservations sélectionnées"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('<int:reservation_id>/confirmer/', self.admin_site.admin_view(self.confirmer_view), name='reservation-confirmer'),
            path('<int:reservation_id>/refuser/', self.admin_site.admin_view(self.refuser_view), name='reservation-refuser'),
        ]
        return custom_urls + urls

    def confirmer_view(self, request, reservation_id):
        reservation = get_object_or_404(Reservation, pk=reservation_id)
        if reservation.statut == 'en_attente':
            reservation.confirmer(request.user)
            messages.success(request, 'La réservation a été confirmée avec succès.')
        else:
            messages.warning(request, 'Cette réservation ne peut pas être confirmée.')
        return redirect('admin:voyages_reservation_changelist')

    def refuser_view(self, request, reservation_id):
        reservation = get_object_or_404(Reservation, pk=reservation_id)
        if reservation.statut == 'en_attente':
            reservation.refuser(request.user, "Refusé via l'interface d'administration")
            messages.success(request, 'La réservation a été refusée.')
        else:
            messages.warning(request, 'Cette réservation ne peut pas être refusée.')
        return redirect('admin:voyages_reservation_changelist')

    def actions_html(self, obj):
        if obj.statut == 'en_attente':
            confirmer_url = reverse('admin:reservation-confirmer', args=[obj.pk])
            refuser_url = reverse('admin:reservation-refuser', args=[obj.pk])
            return format_html(
                '<a class="button btn btn-success btn-sm me-2" href="{}">Confirmer</a>'
                '<a class="button btn btn-danger btn-sm" href="{}">Refuser</a>',
                confirmer_url,
                refuser_url
            )
        return '-'
    actions_html.short_description = 'Actions'

    actions = ['confirmer_reservations', 'refuser_reservations']

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'message', 'created_at', 'read')
    list_filter = ('read', 'created_at')
    search_fields = ('user__username', 'message')
