import random
from datetime import timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.utils import timezone
from django.contrib import messages
from django.db.models import F
from django.conf import settings

# Imports des modèles de l'application gestion_stock
from .models import UserOTP
from gestion_stock.models import Produit, BonCommande, BonLivraison,TypeProduit

User = get_user_model()

# ==========================================
# 1. DASHBOARD PRINCIPAL
# ==========================================
from django.db.models import Sum, Q, Value, F
from django.db.models.functions import Coalesce
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.contrib.auth.models import User
from gestion_stock.models import Produit, BonCommande, BonLivraison, TypeProduit


@login_required
def home(request):
    """Calcul des statistiques, flux en attente et ventes par catégorie"""
    aujourdhui = timezone.now().date()
    
    # 1. Statistiques Rapides
    total_ventes_jour = BonCommande.objects.filter(statut='LIVRE', date_commande__date=aujourdhui).count()
    ruptures_count = Produit.objects.filter(stock_actuel__lte=0).count()
    alertes_liste = Produit.objects.filter(stock_actuel__gt=0, stock_actuel__lte=F('seuil_alerte')).order_by('stock_actuel')[:5]
    staff_count = User.objects.filter(is_active=True).count()

    # 2. Flux à Valider
    attentes_entrees = BonLivraison.objects.filter(statut='BROUILLON').select_related('fournisseur').order_by('-date_creation')
    attentes_sorties = BonCommande.objects.filter(statut='EN_ATTENTE').select_related('client').order_by('-date_commande')
    dernieres_ventes = BonCommande.objects.filter(statut='LIVRE').select_related('client').order_by('-date_commande')[:5]

    # 3. Statistiques par Type de Produit
    stats_types = TypeProduit.objects.annotate(
        total_vendus=Coalesce(
            Sum(
                'produit__lignecommande__quantite', 
                filter=Q(produit__lignecommande__commande__statut='LIVRE')
            ),
            Value(0)
        )
    ).order_by('-total_vendus')[:6]

    # 4. Données Graphique
    jours_graph = []
    ventes_graph = []
    for i in range(6, -1, -1):
        date_j = aujourdhui - timedelta(days=i)
        jours_graph.append(date_j.strftime('%a')) 
        count = BonCommande.objects.filter(statut='LIVRE', date_commande__date=date_j).count()
        ventes_graph.append(count)

    context = {
        'total_ventes': total_ventes_jour,
        'ruptures_count': ruptures_count,
        'staff_count': staff_count,
        'alertes_liste': alertes_liste,
        'attentes_entrees': attentes_entrees,
        'attentes_sorties': attentes_sorties,
        'dernieres_ventes': dernieres_ventes,
        'stats_types': stats_types, 
        'jours_graph': jours_graph,
        'ventes_graph': ventes_graph,
        'peremptions_count': 0, 
    }
    return render(request, 'teste/dashboard.html', context)# ==========================================
# 2. AUTHENTIFICATION (MFA / OTP)
# ==========================================

def login_step_1(request):
    """Étape 1 : Identifiants et envoi du code par mail"""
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
                messages.error(request, "Erreur d'envoi d'email. Vérifiez la configuration SMTP.")
        else:
            messages.error(request, "Identifiants incorrects.")
            
    return render(request, 'teste/login.html')

def login_step_2_verify(request):
    """Étape 2 : Validation du code OTP"""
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
            return redirect('dashboard')
        else:
            messages.error(request, "Code incorrect ou expiré.")
            
    return render(request, 'teste/otp_verify.html')

def logout_view(request):
    logout(request)
    return redirect('login')


# ==========================================
# 3. GESTION DES UTILISATEURS
# ==========================================

@login_required
def users_management_view(request):
    """Liste des collaborateurs"""
    utilisateurs = User.objects.all().order_by('-date_joined')
    groupes = Group.objects.all()
    return render(request, 'teste/users_pharmacie.html', {
        'utilisateurs': utilisateurs,
        'groupes': groupes
    })

@login_required
def create_user_pharmacy(request):
    """Création d'un compte employé avec rôle"""
    if request.method == 'POST':
        nom = request.POST.get('nom_complet')
        username = request.POST.get('username')
        email = request.POST.get('email')
        role_nom = request.POST.get('role')

        if User.objects.filter(username=username).exists():
            messages.error(request, "Cet identifiant est déjà utilisé.")
            return redirect('users_list')

        try:
            # Mot de passe par défaut
            pw = "PharmaPassword123" 
            user = User.objects.create_user(
                username=username,
                email=email,
                password=pw, 
                first_name=nom
            )

            if role_nom:
                groupe, _ = Group.objects.get_or_create(name=role_nom)
                user.groups.add(groupe)
            
            # Notification email
            send_mail(
                'Bienvenue sur PharmaFlex',
                f'Bonjour {nom},\n\nVotre compte est prêt.\nLogin: {username}\nPass: {pw}',
                settings.DEFAULT_FROM_EMAIL,
                [email],
                fail_silently=True,
            )

            messages.success(request, f"Compte de {nom} créé avec succès.")
        except Exception as e:
            messages.error(request, f"Erreur : {e}")

    return redirect('users_list')