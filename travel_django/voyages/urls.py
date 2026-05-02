from django.urls import path
from . import views

app_name = 'voyages'

urlpatterns = [
    path('', views.AccueilView.as_view(), name='accueil'),
    path('liste/', views.VoyageListView.as_view(), name='liste_voyages'),
    path('voyage/<int:pk>/', views.VoyageDetailView.as_view(), name='detail_voyage'),
    path('voyage/creer/', views.CreerVoyageView.as_view(), name='creer_voyage'),
    path('voyage/<int:pk>/modifier/', views.VoyageUpdateView.as_view(), name='modifier_voyage'),
    path('voyage/<int:pk>/supprimer/', views.VoyageDeleteView.as_view(), name='supprimer_voyage'),
    path('voyage/<int:pk>/reserver/', views.ReserverVoyageView.as_view(), name='reserver_voyage'),
    path('mes-reservations/', views.mes_reservations, name='mes_reservations'),
    path('reservation/<int:pk>/', views.detail_reservation, name='detail_reservation'),
    path('reservation/<int:pk>/annuler/', views.annuler_reservation, name='annuler_reservation'),
    path('reservation/<int:pk>/valider/', views.valider_reservation, name='valider_reservation'),
    path('gerer-reservations/', views.gerer_reservations, name='gerer_reservations'),
    path('notification/mark-all-read/', views.mark_all_notifications_read, name='mark_all_notifications_read'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-dashboard/reports/', views.admin_reports, name='admin_reports'),
    path('admin-dashboard/change-user-type/', views.change_user_type, name='change_user_type'),
    path('payer-reservation/<int:pk>/', views.payer_reservation, name='payer_reservation'),
] 