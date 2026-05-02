from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from .models import Utilisateur

@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    list_display = ('email', 'username', 'type_utilisateur', 'date_joined', 'is_active')
    list_filter = ('type_utilisateur', 'is_active', 'is_staff')
    search_fields = ('email', 'username', 'first_name', 'last_name')
    ordering = ('-date_joined',)
    
    fieldsets = UserAdmin.fieldsets + (
        ('Informations supplémentaires', {
            'fields': ('type_utilisateur', 'photo_profil', 'numero_telephone',
                      'date_naissance', 'adresse', 'points_fidelite')
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Informations supplémentaires', {
            'fields': ('email', 'type_utilisateur', 'numero_telephone')
        }),
    )

    actions = ['promouvoir_agent', 'retrograder_standard']

    def promouvoir_agent(self, request, queryset):
        queryset.update(type_utilisateur='agent')
    promouvoir_agent.short_description = "Promouvoir les utilisateurs sélectionnés en agents"

    def retrograder_standard(self, request, queryset):
        queryset.update(type_utilisateur='standard')
    retrograder_standard.short_description = "Rétrograder les utilisateurs sélectionnés en standard"

    def date_inscription(self, obj):
        return obj.date_joined.strftime('%d/%m/%Y')
    date_inscription.short_description = "Date d'inscription"
    
    def est_actif(self, obj):
        return format_html(
            '<span style="color: {};">{}</span>',
            '#28a745' if obj.is_active else '#dc3545',
            'Actif' if obj.is_active else 'Inactif'
        )
    est_actif.short_description = 'Statut'
    
    def afficher_photo(self, obj):
        if obj.photo_profil:
            return format_html(
                '<img src="{}" style="width: 50px; height: 50px; border-radius: 50%; object-fit: cover;"/>',
                obj.photo_profil.url
            )
        return format_html(
            '<div style="width: 50px; height: 50px; border-radius: 50%; background-color: #6c757d; display: flex; align-items: center; justify-content: center; color: white;">?</div>'
        )
    afficher_photo.short_description = 'Photo'
