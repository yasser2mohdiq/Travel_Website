from django.contrib import admin
from django.utils.html import format_html
from django.contrib import messages
from .models import Notification, ModeleEmail

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('titre', 'type', 'utilisateur', 'date_creation', 'est_lu', 'liens_associes')
    list_filter = ('type', 'date_creation')
    search_fields = ('titre', 'message', 'utilisateur__email')
    readonly_fields = ('date_creation',)
    
    fieldsets = (
        ('Informations de la notification', {
            'fields': ('utilisateur', 'type', 'titre', 'message')
        }),
        ('Liens et références', {
            'fields': ('voyage', 'reservation', 'lien')
        }),
        ('Statut', {
            'fields': ('lu', 'date_creation')
        }),
    )
    
    def est_lu(self, obj):
        return format_html(
            '<span style="color: {};">{}</span>',
            '#28a745' if obj.lu else '#dc3545',
            'Lu' if obj.lu else 'Non lu'
        )
    est_lu.short_description = 'État'
    
    def liens_associes(self, obj):
        liens = []
        if obj.voyage:
            liens.append(
                format_html('<a href="{}" class="button">Voir le voyage</a>', 
                          f'/admin/voyages/voyage/{obj.voyage.id}/change/')
            )
        if obj.reservation:
            liens.append(
                format_html('<a href="{}" class="button">Voir la réservation</a>', 
                          f'/admin/voyages/reservation/{obj.reservation.id}/change/')
            )
        return format_html(' | '.join(liens)) if liens else '-'
    liens_associes.short_description = 'Liens associés'

@admin.register(ModeleEmail)
class ModeleEmailAdmin(admin.ModelAdmin):
    list_display = ('nom', 'sujet', 'date_modification')
    search_fields = ('nom', 'sujet', 'contenu')
    readonly_fields = ('date_creation', 'date_modification')
    
    fieldsets = (
        ('Informations du modèle', {
            'fields': ('nom', 'sujet', 'contenu')
        }),
        ('Métadonnées', {
            'fields': ('date_creation', 'date_modification'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        # Validation du contenu du modèle
        if not all(var in obj.contenu for var in ['{{nom}}', '{{prenom}}']):
            messages.warning(request, 'Le modèle devrait contenir les variables {{nom}} et {{prenom}}')
        super().save_model(request, obj, form, change)
