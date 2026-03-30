from django.urls import path
from . import views

app_name = 'gestion_stock'

urlpatterns = [
    # Paramétrage
    path('type-produit/nouveau/', views.creer_type_produit, name='creer_type_produit'),
    path('fournisseur/nouveau/', views.creer_fournisseur, name='creer_fournisseur'),
    path('client/nouveau/', views.creer_client, name='creer_client'),
    
    # Produits
    path('produits/', views.liste_produits, name='liste_produits'),
    path('produit/nouveau/', views.creer_produit, name='creer_produit'),
    
    # Livraison (Entrée)
    path('livraison/nouveau/', views.creer_bon_livraison, name='creer_bon'),
    path('livraison/<int:bon_id>/ajouter/', views.ajouter_lignes_livraison, name='ajouter_lignes_livraison'),
    path('livraison/<int:bon_id>/confirmation/', views.confirmer_quantites, name='confirmer_quantites'),
    path('livraison/<int:bon_id>/valider/', views.valider_livraison_finale, name='valider_livraison'),
    path('vente/valider/<int:commande_id>/', views.valider_sortie_definitive, name='valider_sortie_stock'),
    # Vente (Sortie)
    path('commande/nouvelle/', views.creer_commande_client, name='creer_commande'),
    path('commande/<int:commande_id>/finaliser/', views.finaliser_vente, name='finaliser_vente'),
]