from django.urls import path
from . import views

app_name = 'notifications'

urlpatterns = [
    path('', views.liste_notifications, name='liste_notifications'),
    path('marquer-lu/<int:notification_id>/', views.marquer_comme_lu, name='marquer_comme_lu'),
    path('marquer-tout-lu/', views.marquer_toutes_comme_lues, name='marquer_toutes_comme_lues'),
    path('supprimer/<int:notification_id>/', views.supprimer_notification, name='supprimer_notification'),
] 