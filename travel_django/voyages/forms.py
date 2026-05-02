from django import forms
from django.core.exceptions import ValidationError
from .models import Voyage, OptionVoyage, Itineraire, CategorieVoyage, Reservation
from django.forms import inlineformset_factory
from django.utils import timezone
from django.core.validators import MinValueValidator

class VoyageForm(forms.ModelForm):
    class Meta:
        model = Voyage
        fields = ['titre', 'description', 'lieu_depart', 'destination', 'date_depart', 'date_retour', 'prix', 'places_disponibles', 'image', 'categories']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'date_depart': forms.DateInput(attrs={'type': 'date'}),
            'date_retour': forms.DateInput(attrs={'type': 'date'}),
            'categories': forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field_name != 'categories':
                field.widget.attrs['class'] = 'form-control'
            else:
                field.widget.attrs['class'] = 'form-check-input'
                field.queryset = CategorieVoyage.objects.all()
                field.required = True

    def clean(self):
        cleaned_data = super().clean()
        date_depart = cleaned_data.get('date_depart')
        date_retour = cleaned_data.get('date_retour')
        categories = cleaned_data.get('categories')
        
        if date_depart and date_retour:
            if date_depart >= date_retour:
                raise ValidationError("La date de retour doit être postérieure à la date de départ.")
            if date_depart < timezone.now().date():
                raise ValidationError("La date de départ ne peut pas être dans le passé.")
        
        if not categories:
            self.add_error('categories', 'Veuillez sélectionner au moins une catégorie.')
        
        return cleaned_data

class OptionVoyageForm(forms.ModelForm):
    class Meta:
        model = OptionVoyage
        fields = ['nom', 'description', 'prix']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'

class ItineraireForm(forms.ModelForm):
    class Meta:
        model = Itineraire
        fields = ['jour', 'nom', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'jour': forms.NumberInput(attrs={'min': 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'

class ItineraireFormSet(forms.BaseInlineFormSet):
    def clean(self):
        cleaned_data = []
        jours = []
        
        for form in self.forms:
            if form.is_valid():
                if not form.cleaned_data.get('DELETE', False):
                    jour = form.cleaned_data.get('jour')
                    if jour in jours:
                        raise ValidationError("Chaque jour de l'itinéraire doit être unique.")
                    jours.append(jour)
                    cleaned_data.append(form.cleaned_data)
        
        if not cleaned_data:
            raise ValidationError("Au moins un jour d'itinéraire est requis.")
        
        return cleaned_data

# Formsets pour les options et l'itinéraire
OptionVoyageFormSet = inlineformset_factory(
    Voyage, 
    OptionVoyage,
    form=OptionVoyageForm,
    extra=1,
    can_delete=True,
    fields=['nom', 'description', 'prix']
)

ItineraireFormSetFactory = inlineformset_factory(
    Voyage, 
    Itineraire,
    form=ItineraireForm,
    formset=ItineraireFormSet,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True,
    fields=['jour', 'nom', 'description']
)

class ReservationForm(forms.ModelForm):
    ages_enfants = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: 5, 7, 12'
        }),
        help_text="Entrez les âges des enfants séparés par des virgules"
    )

    class Meta:
        model = Reservation
        fields = [
            'nom', 'prenom', 'email', 'telephone',
            'nombre_adultes', 'nombre_enfants', 'ages_enfants',
            'options_choisies', 'repas_speciaux', 'commentaires'
        ]
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'prenom': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control'}),
            'nombre_adultes': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'nombre_enfants': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'options_choisies': forms.CheckboxSelectMultiple(),
            'repas_speciaux': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Ex: végétarien, allergies, etc.'
            }),
            'commentaires': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
        }

    def __init__(self, *args, voyage=None, **kwargs):
        super().__init__(*args, **kwargs)
        if voyage:
            self.fields['options_choisies'].queryset = voyage.options.all()
            self.voyage = voyage

    def clean(self):
        cleaned_data = super().clean()
        nombre_adultes = cleaned_data.get('nombre_adultes', 0)
        nombre_enfants = cleaned_data.get('nombre_enfants', 0)
        ages_enfants = cleaned_data.get('ages_enfants', '')

        # Vérifier le nombre total de personnes
        nombre_total = nombre_adultes + nombre_enfants
        if nombre_total <= 0:
            raise forms.ValidationError("Le nombre total de personnes doit être supérieur à 0")

        # Vérifier les places disponibles
        if hasattr(self, 'voyage') and nombre_total > self.voyage.places_disponibles:
            raise forms.ValidationError(
                f"Désolé, il ne reste que {self.voyage.places_disponibles} place(s) disponible(s)"
            )

        # Vérifier et formater les âges des enfants
        if nombre_enfants > 0:
            if not ages_enfants:
                raise forms.ValidationError("Veuillez indiquer l'âge des enfants")
            try:
                ages = [int(age.strip()) for age in ages_enfants.split(',')]
                if len(ages) != nombre_enfants:
                    raise forms.ValidationError(
                        f"Veuillez indiquer {nombre_enfants} âges d'enfants"
                    )
                if any(age < 0 or age >= 18 for age in ages):
                    raise forms.ValidationError(
                        "Les âges des enfants doivent être entre 0 et 17 ans"
                    )
                cleaned_data['ages_enfants'] = ages
            except ValueError:
                raise forms.ValidationError(
                    "Format invalide pour les âges. Utilisez des nombres séparés par des virgules"
                )

        # Calculer le nombre total de personnes
        cleaned_data['nombre_personnes'] = nombre_total

        return cleaned_data 