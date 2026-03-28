# from django.contrib import admin
# from .models import *

# admin.site.register(Produit)
# admin.site.register(TypeProduit)
# admin.site.register(Fournisseur)
# admin.site.register(Client)
# admin.site.register(BonLivraison)
# admin.site.register(LigneLivraison)
# admin.site.register(BonCommande)
# admin.site.register(LigneCommande)

from django.contrib import admin
from .models import (
    Produit, TypeProduit, Fournisseur, Client, 
    BonLivraison, LigneLivraison, 
    BonCommande, LigneCommande
)

# --- CONFIGURATION DES LIGNES (INLINES) ---

class LigneLivraisonInline(admin.TabularInline):
    model = LigneLivraison
    extra = 1  # Nombre de lignes vides affichées par défaut
    autocomplete_fields = ['produit'] # Permet de chercher un produit rapidement

class LigneCommandeInline(admin.TabularInline):
    model = LigneCommande
    extra = 1
    autocomplete_fields = ['produit']

# --- CONFIGURATION DES BONS ---

@admin.register(BonLivraison)
class BonLivraisonAdmin(admin.ModelAdmin):
    list_display = ('numero', 'fournisseur', 'statut', 'date_creation')
    list_filter = ('statut', 'fournisseur')
    search_fields = ('numero',)
    inlines = [LigneLivraisonInline] # Affiche les produits reçus dans le bon

@admin.register(BonCommande)
class BonCommandeAdmin(admin.ModelAdmin):
    list_display = ('id', 'client', 'statut', 'date_commande')
    list_filter = ('statut', 'client')
    inlines = [LigneCommandeInline] # Affiche les produits vendus dans la commande

# --- CONFIGURATION DES PRODUITS ---

@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = ('designation', 'type_produit', 'prix_vente', 'stock_actuel', 'seuil_alerte')
    list_filter = ('type_produit',)
    search_fields = ('designation',)
    # Obligatoire pour que autocomplete_fields fonctionne dans les Inlines
    ordering = ('designation',)

# --- CONFIGURATION SIMPLE POUR LE RESTE ---

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('nom', 'email', 'telephone')
    search_fields = ('nom',)

@admin.register(Fournisseur)
class FournisseurAdmin(admin.ModelAdmin):
    list_display = ('nom', 'email', 'telephone')
    search_fields = ('nom',)

admin.site.register(TypeProduit)