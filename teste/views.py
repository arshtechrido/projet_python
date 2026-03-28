import random
import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.utils import timezone
from django.contrib import messages
from django.db.models import F, Sum, Count
from datetime import timedelta
from django.conf import settings  # <--- AJOUTE CETTE LIGNE

# Imports des modèles locaux et de l'application gestion_stock
from .models import UserOTP
from gestion_stock.models import Produit, BonCommande

User = get_user_model()

# ==========================================
# 1. DASHBOARD RÉEL (PAGE D'ACCUEIL)
# ==========================================
# @login_required
# def home(request):
#     """Calcule les statistiques réelles pour le dashboard"""
#     aujourdhui = timezone.now().date()
    
#     # 1. Ventes du jour (Nombre de commandes livrées aujourd'hui)
#     total_ventes = BonCommande.objects.filter(
#         statut='LIVRE', 
#         date_commande__date=aujourdhui
#     ).count()

#     # 2. Produits en Rupture (Stock <= 0)
#     ruptures = Produit.objects.filter(stock_actuel__lte=0).count()

#     # 3. Alertes de Stock (Stock > 0 mais <= seuil_alerte)
#     alertes_liste = Produit.objects.filter(
#         stock_actuel__gt=0, 
#         stock_actuel__lte=F('seuil_alerte')
#     ).order_by('stock_actuel')[:5]

#     # 4. Staff Actif
#     staff_count = User.objects.filter(is_active=True).count()

#     # 5. Données pour le Graphique ApexCharts (7 derniers jours)
#     jours_graph = []
#     ventes_graph = []
    
#     for i in range(6, -1, -1):
#         date_j = aujourdhui - timedelta(days=i)
#         # Formatage des jours : Lun, Mar...
#         jours_graph.append(date_j.strftime('%a')) 
#         count = BonCommande.objects.filter(
#             statut='LIVRE', 
#             date_commande__date=date_j
#         ).count()
#         ventes_graph.append(count)

#     # --- SÉCURITÉ POUR LE JAVASCRIPT ---
#     # Si les listes sont vides (nouveau projet), on force des valeurs par défaut
#     if not ventes_graph:
#         ventes_graph = [0, 0, 0, 0, 0, 0, 0]
#     if not jours_graph:
#         jours_graph = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim']

#     context = {
#         'total_ventes': total_ventes or 0,
#         'ruptures_count': ruptures or 0,
#         'staff_count': staff_count or 0,
#         'alertes_liste': alertes_liste,
#         'jours_graph': jours_graph,   # Liste Python ['Lun', 'Mar'...]
#         'ventes_graph': ventes_graph, # Liste Python [10, 20...]
#         'peremptions_count': 0, 
#     }
    
#     return render(request, 'teste/dashboard.html', context

@login_required
def home(request):
    """Calcule les statistiques réelles pour le dashboard"""
    aujourdhui = timezone.now().date()
    
    # 1. Ventes du jour (Nombre de commandes livrées aujourd'hui)
    total_ventes = BonCommande.objects.filter(
        statut='LIVRE', 
        date_commande__date=aujourdhui
    ).count()

    # 2. Produits en Rupture (Stock <= 0)
    ruptures = Produit.objects.filter(stock_actuel__lte=0).count()

    # 3. Alertes de Stock (Stock > 0 mais <= seuil_alerte)
    alertes_liste = Produit.objects.filter(
        stock_actuel__gt=0, 
        stock_actuel__lte=F('seuil_alerte')
    ).order_by('stock_actuel')[:5]

    # 4. Staff Actif
    staff_count = User.objects.filter(is_active=True).count()

    # ==========================================
    # AJOUT : DERNIÈRES OPÉRATIONS (VENTES)
    # ==========================================
    # On récupère les 5 dernières commandes avec le nom du client
    # On peut aussi calculer le total si tu as un champ 'total' ou via une somme
    dernieres_ventes = BonCommande.objects.all().select_related('client').order_by('-date_commande')[:5]

    # 5. Données pour le Graphique ApexCharts (7 derniers jours)
    jours_graph = []
    ventes_graph = []
    
    for i in range(6, -1, -1):
        date_j = aujourdhui - timedelta(days=i)
        jours_graph.append(date_j.strftime('%a')) 
        count = BonCommande.objects.filter(
            statut='LIVRE', 
            date_commande__date=date_j
        ).count()
        ventes_graph.append(count)

    # --- SÉCURITÉ POUR LE JAVASCRIPT ---
    if not ventes_graph:
        ventes_graph = [0, 0, 0, 0, 0, 0, 0]
    if not jours_graph:
        jours_graph = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim']

    context = {
        'total_ventes': total_ventes or 0,
        'ruptures_count': ruptures or 0,
        'staff_count': staff_count or 0,
        'alertes_liste': alertes_liste,
        'dernieres_ventes': dernieres_ventes, # <--- NOUVELLE VARIABLE
        'jours_graph': jours_graph,
        'ventes_graph': ventes_graph,
        'peremptions_count': 0, 
    }
    
    return render(request, 'teste/dashboard.html', context)
# ==========================================
# 2. SYSTÈME D'AUTHENTIFICATION (MFA / OTP)
# ==========================================

def login_step_1(request):
    """Étape 1 : Vérification login/pass et envoi OTP"""
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(username=u, password=p)
        
        if user is not None:
            otp = str(random.randint(100000, 999999))
            UserOTP.objects.update_or_create(
                user=user, 
                defaults={'otp_code': otp, 'created_at': timezone.now()}
            )
            
            try:
                send_mail(
                    'PharmaFlex : Votre code de sécurité',
                    f'Bonjour {user.first_name}, votre code de connexion est : {otp}',
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                    fail_silently=False,
                )
                request.session['mfa_user_id'] = user.id
                return redirect('otp_verify')
            except Exception:
                messages.error(request, "Erreur d'envoi d'email. Vérifiez votre connexion internet.")
        else:
            messages.error(request, "Identifiants incorrects.")
            
    return render(request, 'teste/login.html')

def login_step_2_verify(request):
    """Étape 2 : Vérification du code reçu par mail"""
    user_id = request.session.get('mfa_user_id')
    if not user_id:
        return redirect('login')

    if request.method == 'POST':
        code_saisi = request.POST.get('otp_code')
        user_otp = UserOTP.objects.filter(user_id=user_id).first()
        
        if user_otp and user_otp.is_valid() and user_otp.otp_code == code_saisi:
            user = User.objects.get(id=user_id)
            login(request, user)
            del request.session['mfa_user_id']
            return redirect('dashboard') # Redirige vers le dashboard réel
        else:
            messages.error(request, "Code incorrect ou expiré.")
            
    return render(request, 'teste/otp_verify.html')

def logout_view(request):
    logout(request)
    return redirect('login')

# ==========================================
# 3. GESTION DU PERSONNEL
# ==========================================

@login_required
def users_management_view(request):
    """Affiche la liste des collaborateurs et le formulaire d'ajout"""
    utilisateurs = User.objects.all().order_by('-date_joined')
    groupes = Group.objects.all()
    return render(request, 'teste/users_pharmacie.html', {
        'utilisateurs': utilisateurs,
        'groupes': groupes
    })

@login_required
def create_user_pharmacy(request):
    """Création d'un nouvel employé et assignation de rôle"""
    if request.method == 'POST':
        nom = request.POST.get('nom_complet')
        username = request.POST.get('username')
        email = request.POST.get('email')
        role_nom = request.POST.get('role') # Récupère le rôle du select

        # --- SÉCURITÉ ---
        if User.objects.filter(username=username).exists():
            messages.error(request, "Cet identifiant (Login) est déjà utilisé.")
            return redirect('users_list')

        try:
            # 1. Création avec create_user (indispensable pour le hachage)
            # J'utilise le mot de passe de ton choix
            password_provisoire = "PharmaPassword123" 
            
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password_provisoire, 
                first_name=nom
            )

            # 2. Assignation au groupe
            if role_nom:
                # On récupère ou on crée le groupe s'il n'existe pas
                groupe, created = Group.objects.get_or_create(name=role_nom)
                user.groups.add(groupe)
            
            # 3. Email de bienvenue (Optionnel : vérifie tes paramètres SMTP)
            try:
                send_mail(
                    'Bienvenue sur PharmaFlex',
                    f'Bonjour {nom},\n\nVotre compte a été créé.\nIdentifiant: {username}\nMot de passe: {password_provisoire}',
                    settings.DEFAULT_FROM_EMAIL,
                    [email],
                    fail_silently=True,
                )
            except:
                pass # Évite de faire planter la création si l'email échoue

            messages.success(request, f"Collaborateur {nom} ajouté. Login: {username}")
            
        except Exception as e:
            messages.error(request, f"Erreur technique : {e}")

    return redirect('users_list')