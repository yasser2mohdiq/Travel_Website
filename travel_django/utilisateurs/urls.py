from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'utilisateurs'

urlpatterns = [
    # URLs d'authentification
    path('connexion/', views.ConnexionView.as_view(), name='connexion'),
    path('deconnexion/', views.deconnexion, name='deconnexion'),
    path('inscription/', views.inscription, name='inscription'),
    
    # Gestion du profil
    path('profil/', views.profil, name='profil'),
    path('profil/modifier/', views.modifier_profil, name='modifier_profil'),
    path('tableau-de-bord/', views.dashboard, name='tableau_bord'),
    path('tableau-de-bord-agent/', views.tableau_bord_agent, name='tableau_bord_agent'),
    
    # Administration des utilisateurs (accès administrateur uniquement)
    path('admin/utilisateurs/', views.liste_utilisateurs, name='liste_utilisateurs'),
    path('admin/utilisateurs/<int:user_id>/', views.detail_utilisateur, name='detail_utilisateur'),
    path('admin/utilisateurs/<int:user_id>/supprimer/', views.supprimer_utilisateur, name='supprimer_utilisateur'),
    path('admin/utilisateurs/<int:user_id>/changer-type/', views.changer_type_utilisateur, name='changer_type_utilisateur'),
    
    # Réinitialisation du mot de passe
    path('mot-de-passe-oublie/', 
         auth_views.PasswordResetView.as_view(
             template_name='utilisateurs/mot_de_passe_oublie.html',
             email_template_name='utilisateurs/email_reinitialisation.html',
             subject_template_name='utilisateurs/sujet_email_reinitialisation.txt'
         ),
         name='password_reset'),
    path('mot-de-passe-oublie/envoye/', 
         auth_views.PasswordResetDoneView.as_view(
             template_name='utilisateurs/mot_de_passe_oublie_envoye.html'
         ),
         name='password_reset_done'),
    path('reinitialiser-mot-de-passe/<uidb64>/<token>/',
         auth_views.PasswordResetConfirmView.as_view(
             template_name='utilisateurs/reinitialiser_mot_de_passe.html'
         ),
         name='password_reset_confirm'),
    path('reinitialiser-mot-de-passe/termine/',
         auth_views.PasswordResetCompleteView.as_view(
             template_name='utilisateurs/mot_de_passe_reinitialise.html'
         ),
         name='password_reset_complete'),
    
    # Nouvelles URLs pour la gestion des utilisateurs
    path('gestion/', views.gestion_utilisateurs, name='gestion_utilisateurs'),
    path('modifier/<int:user_id>/', views.modifier_utilisateur, name='modifier_utilisateur'),
    path('type/<int:user_id>/', views.modifier_type_utilisateur, name='modifier_type_utilisateur'),
    path('desactiver/<int:user_id>/', views.desactiver_utilisateur, name='desactiver_utilisateur'),
    path('activer/<int:user_id>/', views.activer_utilisateur, name='activer_utilisateur'),
] 