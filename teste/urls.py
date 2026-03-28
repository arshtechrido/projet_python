from django.urls import path
from django.views.generic.base import RedirectView # Import pour la redirection
from . import views

urlpatterns = [
    # --- REDIRECTION AUTOMATIQUE AU DÉMARRAGE ---
    # Maintenant, l'adresse de base (http://127.0.0.1:8000/) renvoie au login
    path('', RedirectView.as_view(url='login/'), name='root_redirect'),

    # --- DASHBOARD (On change son URL pour ne pas créer de boucle) ---
    path('dashboard/', views.home, name='dashboard'),

    # --- AUTHENTIFICATION ---
    path('login/', views.login_step_1, name='login'),
    path('verify-otp/', views.login_step_2_verify, name='otp_verify'),
    path('logout/', views.logout_view, name='logout'),

    # --- GESTION DU PERSONNEL ---
    path('users_list/', views.users_management_view, name='users_list'),
    path('user_create/', views.create_user_pharmacy, name='user_create'),
]