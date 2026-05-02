from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.contrib import messages
from .models import Notification

@login_required
def liste_notifications(request):
    """Affiche la liste des notifications de l'utilisateur"""
    notifications = Notification.objects.filter(
        utilisateur=request.user
    ).order_by('-date_creation')
    non_lues = notifications.filter(est_lue=False).count()
    
    # Pagination
    paginator = Paginator(notifications, 10)  # 10 notifications par page
    page = request.GET.get('page')
    notifications_page = paginator.get_page(page)
    
    context = {
        'notifications': notifications_page,
        'non_lues': non_lues,
    }
    return render(request, 'notifications/liste_notifications.html', context)

@login_required
def marquer_comme_lu(request, notification_id):
    """Marque une notification comme lue"""
    notification = get_object_or_404(Notification, id=notification_id, utilisateur=request.user)
    notification.est_lue = True
    notification.save()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success'})
    
    messages.success(request, 'Notification marquée comme lue.')
    return redirect('notifications:liste_notifications')

@login_required
def marquer_toutes_comme_lues(request):
    """Marque toutes les notifications comme lues"""
    Notification.objects.filter(utilisateur=request.user, est_lue=False).update(est_lue=True)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success'})
    
    messages.success(request, 'Toutes les notifications ont été marquées comme lues.')
    return redirect('notifications:liste_notifications')

@login_required
def supprimer_notification(request, notification_id):
    """Supprime une notification"""
    notification = get_object_or_404(Notification, id=notification_id, utilisateur=request.user)
    notification.delete()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success'})
    
    messages.success(request, 'Notification supprimée.')
    return redirect('notifications:liste_notifications')
