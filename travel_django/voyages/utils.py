from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from .models import Notification

def envoyer_email_confirmation_reservation(reservation):
    """
    Envoie un email de confirmation pour une réservation
    """
    sujet = f'Confirmation de votre réservation - {reservation.voyage.nom}'
    
    # Contexte pour le template
    context = {
        'reservation': reservation,
        'utilisateur': reservation.utilisateur,
        'voyage': reservation.voyage,
    }
    
    # Rendu du message HTML
    message_html = render_to_string('emails/confirmation_reservation.html', context)
    
    # Version texte simple du message
    message_texte = f"""
    Bonjour {reservation.utilisateur.get_full_name()},
    
    Nous confirmons votre réservation pour le voyage : {reservation.voyage.nom}
    
    Détails de la réservation :
    - Numéro de réservation : #{reservation.id}
    - Date de départ : {reservation.voyage.date_depart}
    - Nombre de personnes : {reservation.nombre_personnes}
    - Prix total : {reservation.prix_total} €
    
    Merci de votre confiance !
    
    L'équipe de l'agence de voyage
    """
    
    # Envoi de l'email
    send_mail(
        subject=sujet,
        message=message_texte,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[reservation.utilisateur.email],
        html_message=message_html,
        fail_silently=False,
    )

def send_reservation_reminder(reservation):
    subject = f"Rappel : Votre voyage '{reservation.voyage.titre}' approche !"
    message_html = render_to_string('voyages/emails/reminder.html', {'reservation': reservation})
    send_mail(subject, '', settings.DEFAULT_FROM_EMAIL, [reservation.email], html_message=message_html)
    create_notification(reservation.utilisateur, f"Rappel : Votre voyage '{reservation.voyage.titre}' part dans 72h.")

def send_reservation_update(reservation, update_type):
    subject = f"Votre réservation a été {update_type}"
    message_html = render_to_string('voyages/emails/update.html', {'reservation': reservation, 'update_type': update_type})
    send_mail(subject, '', settings.DEFAULT_FROM_EMAIL, [reservation.email], html_message=message_html)
    create_notification(reservation.utilisateur, f"Votre réservation pour '{reservation.voyage.titre}' a été {update_type}.")

def send_promotional_email(user, offer):
    subject = f"Offre spéciale : {offer.title}"
    message_html = render_to_string('voyages/emails/promo.html', {'user': user, 'offer': offer})
    send_mail(subject, '', settings.DEFAULT_FROM_EMAIL, [user.email], html_message=message_html)
    create_notification(user, f"Nouvelle offre spéciale : {offer.title}")

def create_notification(user, message, link=None):
    Notification.objects.create(user=user, message=message, link=link) 