from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from .models import (
    Produit, TypeProduit, BonLivraison, LigneLivraison, 
    BonCommande, LigneCommande, Fournisseur, Client
)
from .decorators import roles_requis 

# ==========================================
# 1. PARAMÉTRAGE (AJOUTS)
# ==========================================

@login_required
@permission_required('gestion_stock.add_typeproduit', raise_exception=True)
def creer_type_produit(request):
    if request.method == "POST":
        TypeProduit.objects.create(nom=request.POST.get('nom'))
        messages.success(request, "Catégorie de médicament ajoutée.")
        return redirect('gestion_stock:creer_produit')
    return render(request, 'gestion_stock/type_produit.html')

@login_required
@permission_required('gestion_stock.add_fournisseur', raise_exception=True)
def creer_fournisseur(request):
    if request.method == "POST":
        Fournisseur.objects.create(
            nom=request.POST.get('nom'),
            email=request.POST.get('email'),
            telephone=request.POST.get('telephone'),
            adresse=request.POST.get('adresse')
        )
        messages.success(request, "Fournisseur enregistré.")
        return redirect('gestion_stock:creer_bon')
    return render(request, 'gestion_stock/fournisseur.html')

@login_required
def creer_client(request):
    if request.method == "POST":
        Client.objects.create(
            nom=request.POST.get('nom'),
            email=request.POST.get('email'),
            telephone=request.POST.get('telephone')
        )
        messages.success(request, "Client ajouté à la base de données.")
        return redirect('gestion_stock:creer_commande')
    return render(request, 'gestion_stock/client.html')

# ==========================================
# 2. GESTION DES PRODUITS
# ==========================================

@login_required
def liste_produits(request):
    produits = Produit.objects.all().order_by('designation')
    return render(request, 'gestion_stock/list_produits.html', {'produits': produits})

@login_required
@permission_required('gestion_stock.add_produit', raise_exception=True)
def creer_produit(request):
    if request.method == "POST":
        type_id = request.POST.get('type_produit')
        type_obj = get_object_or_404(TypeProduit, id=type_id)
        Produit.objects.create(
            designation=request.POST.get('designation'),
            type_produit=type_obj,
            prix_achat=request.POST.get('prix_achat'),
            prix_vente=request.POST.get('prix_vente'),
            seuil_alerte=request.POST.get('seuil_alerte'),
            stock_actuel=0 
        )
        messages.success(request, "Nouveau médicament créé (Stock à 0).")
        return redirect('gestion_stock:liste_produits')
    
    types = TypeProduit.objects.all()
    return render(request, 'gestion_stock/produits.html', {'types': types})

# ==========================================
# 3. FLUX LIVRAISON (ENTRÉE EN STOCK)
# ==========================================

@login_required
@roles_requis(roles_autorises=['GERANT', 'PHARMACIEN'])
def creer_bon_livraison(request):
    if request.method == "POST":
        fournisseur = get_object_or_404(Fournisseur, id=request.POST.get('fournisseur'))
        bon = BonLivraison.objects.create(
            numero=request.POST.get('numero_bon'), 
            fournisseur=fournisseur,
            statut='BROUILLON'
        )
        return redirect('gestion_stock:ajouter_lignes_livraison', bon_id=bon.id)
    
    fournisseurs = Fournisseur.objects.all()
    return render(request, 'gestion_stock/creer_bon.html', {'fournisseurs': fournisseurs})

@login_required
@roles_requis(roles_autorises=['GERANT', 'PHARMACIEN'])
def ajouter_lignes_livraison(request, bon_id):
    bon = get_object_or_404(BonLivraison, id=bon_id)
    if request.method == "POST":
        produit_id = request.POST.get('produit')
        produit = get_object_or_404(Produit, id=produit_id)
        qty = int(request.POST.get('quantite'))
        LigneLivraison.objects.create(
            bon=bon, 
            produit=produit, 
            quantite_prevue=qty, 
            quantite_recue=0
        )
        messages.success(request, f"Ajouté : {produit.designation}")
        return redirect('gestion_stock:ajouter_lignes_livraison', bon_id=bon.id)
    
    produits = Produit.objects.all()
    return render(request, 'gestion_stock/ajouter_lignes.html', {'bon': bon, 'produits': produits})

@login_required
@roles_requis(roles_autorises=['GERANT', 'PHARMACIEN'])
def confirmer_quantites(request, bon_id):
    bon = get_object_or_404(BonLivraison, id=bon_id)
    if request.method == "POST":
        for ligne in bon.lignes.all():
            ligne.quantite_recue = int(request.POST.get(f'qty_{ligne.id}', 0))
            ligne.save()
        messages.info(request, "Quantités physiques enregistrées.")
        return redirect('gestion_stock:valider_livraison', bon_id=bon.id)
    return render(request, 'gestion_stock/confirmer_quantite.html', {'bon': bon})

@login_required
@roles_requis(roles_autorises=['GERANT'])
def valider_livraison_finale(request, bon_id):
    bon = get_object_or_404(BonLivraison, id=bon_id)
    if bon.valider_et_actualiser_stock():
        messages.success(request, f"Stock mis à jour pour le bon {bon.numero}.")
    return redirect('gestion_stock:liste_produits')

# ==========================================
# 4. FLUX VENTE (SORTIE DU STOCK)
# ==========================================

@login_required
def creer_commande_client(request):
    if request.method == "POST":
        client_id = request.POST.get('client')
        client = get_object_or_404(Client, id=client_id) if client_id else None
        
        commande = BonCommande.objects.create(
            client=client,
            statut='EN_ATTENTE'
        )
        return redirect('gestion_stock:finaliser_vente', commande_id=commande.id)
    
    clients = Client.objects.all()
    return render(request, 'gestion_stock/creer_commande.html', {'clients': clients})

@login_required
def finaliser_vente(request, commande_id):
    commande = get_object_or_404(BonCommande, id=commande_id)
    produits = Produit.objects.filter(stock_actuel__gt=0) 

    if request.method == "POST":
        # OPTION A : VENTE COMPTOIR (Validation immédiate)
        if 'valider_immediat' in request.POST:
            if commande.lignes_commande.exists(): 
                commande.finaliser_commande() # Déduit le stock MAINTENANT
                messages.success(request, "Vente comptoir validée. Stock déduit immédiatement.")
                return redirect('dashboard')
            else:
                messages.error(request, "Le panier est vide.")
        
        # OPTION B : COMMANDE DISTANCE (Mise en attente sur dashboard)
        elif 'enregistrer_distance' in request.POST:
            if commande.lignes_commande.exists():
                messages.info(request, "Commande à distance enregistrée. En attente de validation gérant.")
                return redirect('dashboard')
            else:
                messages.error(request, "Le panier est vide.")

        # ACTION : AJOUTER PRODUIT AU PANIER
        else:
            produit_id = request.POST.get('produit')
            try:
                qty = int(request.POST.get('quantite', 1))
            except (ValueError, TypeError):
                qty = 1

            produit = get_object_or_404(Produit, id=produit_id)

            if produit.stock_actuel >= qty:
                LigneCommande.objects.create(
                    commande=commande,
                    produit=produit,
                    quantite=qty
                )
                messages.success(request, f"{produit.designation} ajouté.")
            else:
                messages.error(request, f"Stock insuffisant ({produit.stock_actuel} dispo).")
            
            return redirect('gestion_stock:finaliser_vente', commande_id=commande.id)

    return render(request, 'gestion_stock/finaliser_vente.html', {
        'commande': commande,
        'produits': produits
    })

@login_required
@roles_requis(roles_autorises=['GERANT', 'PHARMACIEN'])
def valider_sortie_definitive(request, commande_id):
    """ Action déclenchée depuis le Dashboard pour les commandes à distance """
    commande = get_object_or_404(BonCommande, id=commande_id)
    if commande.statut == 'EN_ATTENTE':
        if commande.finaliser_commande():
            messages.success(request, f"Vente #{commande.id} validée. Stock mis à jour.")
        else:
            messages.error(request, "Erreur lors de la validation.")
    return redirect('dashboard')