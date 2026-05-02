from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.utils.translation import gettext_lazy as _
from .models import Utilisateur

class InscriptionForm(UserCreationForm):
    first_name = forms.CharField(
        label=_('Prénom'),
        max_length=30,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    
    last_name = forms.CharField(
        label=_('Nom'),
        max_length=30,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )

    type_utilisateur = forms.ChoiceField(
        choices=Utilisateur.TypeUtilisateur.choices,
        label=_('Type d\'utilisateur'),
        initial=Utilisateur.TypeUtilisateur.STANDARD,
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta(UserCreationForm.Meta):
        model = Utilisateur
        fields = ('username', 'email', 'first_name', 'last_name', 'type_utilisateur',
                 'numero_telephone', 'adresse', 'date_naissance', 'photo_profil')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
        
        self.fields['date_naissance'].widget = forms.DateInput(
            attrs={'type': 'date', 'class': 'form-control'}
        )
        
        # Labels en français
        self.fields['username'].label = _('Nom d\'utilisateur')
        self.fields['email'].label = _('Adresse email')
        self.fields['password1'].label = _('Mot de passe')
        self.fields['password2'].label = _('Confirmation du mot de passe')
        self.fields['numero_telephone'].label = _('Numéro de téléphone')
        self.fields['adresse'].label = _('Adresse')
        self.fields['date_naissance'].label = _('Date de naissance')
        self.fields['photo_profil'].label = _('Photo de profil')

class ModificationProfilForm(forms.ModelForm):
    class Meta:
        model = Utilisateur
        fields = ('email', 'first_name', 'last_name', 'numero_telephone',
                 'date_naissance', 'adresse', 'photo_profil')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
        
        self.fields['date_naissance'].widget = forms.DateInput(
            attrs={'type': 'date', 'class': 'form-control'}
        )

class ModificationUtilisateurForm(forms.ModelForm):
    class Meta:
        model = Utilisateur
        fields = ('email', 'first_name', 'last_name', 'numero_telephone',
                 'date_naissance', 'adresse', 'photo_profil')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
        
        self.fields['date_naissance'].widget = forms.DateInput(
            attrs={'type': 'date', 'class': 'form-control'}
        )

class ModificationUtilisateurAdminForm(UserChangeForm):
    class Meta:
        model = Utilisateur
        fields = ('username', 'email', 'first_name', 'last_name', 'type_utilisateur',
                 'numero_telephone', 'adresse', 'date_naissance', 'photo_profil', 'is_active')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
        
        self.fields['date_naissance'].widget = forms.DateInput(
            attrs={'type': 'date', 'class': 'form-control'}
        )
        
        # Masquer le champ password car il est géré séparément
        if 'password' in self.fields:
            self.fields.pop('password') 