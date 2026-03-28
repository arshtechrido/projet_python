from django.db import models, transaction
from django.core.mail import send_mail
from django.utils import timezone
from django.conf import settings

# --- CONFIGURATION DE BASE ---

class TypeProduit(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.nom

class Produit(models.Model):
    designation = models.CharField(max_length=200)
    type_produit = models.ForeignKey(TypeProduit, on_delete=models.CASCADE)
    prix_achat = models.DecimalField(max_digits=10, decimal_places=2)
    prix_vente = models.DecimalField(max_digits=10, decimal_places=2)
    stock_actuel = models.IntegerField(default=0)  # Ne bouge qu'à la validation
    seuil_alerte = models.IntegerField(default=5)

    def __str__(self):
        return self.designation

class Fournisseur(models.Model):
    nom = models.CharField(max_length=200)
    email = models.EmailField()
    telephone = models.CharField(max_length=20)
    adresse = models.TextField()

    def __str__(self):
        return self.nom

class Client(models.Model):
    nom = models.CharField(max_length=200)
    email = models.EmailField()
    telephone = models.CharField(max_length=20)

    def __str__(self):
        return self.nom

# --- LOGIQUE DE MOUVEMENT (BONS) ---

class BonLivraison(models.Model):
    STATUTS = [
        ('BROUILLON', 'Brouillon'),
        ('VALIDE', 'Validé et Réceptionné'),
    ]
    numero = models.CharField(max_length=50, unique=True)
    fournisseur = models.ForeignKey(Fournisseur, on_delete=models.CASCADE)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_validation = models.DateTimeField(null=True, blank=True)
    statut = models.CharField(max_length=20, choices=STATUTS, default='BROUILLON')

    def valider_et_actualiser_stock(self):
        """
        1. Vérifie si déjà validé
        2. Met à jour le stock physique
        3. Envoie un mail détaillé au fournisseur
        """
        if self.statut == 'VALIDE':
            return False

        with transaction.atomic():
            lignes = self.lignes.all()
            details_produits = ""
            
            for ligne in lignes:
                # Mise à jour du stock réel
                produit = ligne.produit
                produit.stock_actuel += ligne.quantite_recue
                produit.save()
                details_produits += f"- {produit.designation} : {ligne.quantite_recue} reçus\n"

            self.statut = 'VALIDE'
            self.date_validation = timezone.now()
            self.save()

            # Envoi du mail automatique au fournisseur
            sujet = f"Confirmation de Réception - Bon n°{self.numero}"
            message = (
                f"Bonjour {self.fournisseur.nom},\n\n"
                f"Nous vous confirmons le traitement du bon de livraison n°{self.numero}.\n"
                f"Les quantités suivantes ont été intégrées à notre stock :\n\n"
                f"{details_produits}\n"
                f"Date de validation : {self.date_validation.strftime('%d/%m/%Y %H:%M')}\n\n"
                "Cordialement,\nLa Logistique PharmaFlex."
            )
            
            send_mail(
                sujet,
                message,
                settings.DEFAULT_FROM_EMAIL, # Utilise l'email configuré dans settings
                [self.fournisseur.email],
                fail_silently=False
            )
        return True

    def __str__(self):
        return f"BL {self.numero} - {self.fournisseur.nom}"

class LigneLivraison(models.Model):
    bon = models.ForeignKey(BonLivraison, related_name='lignes', on_delete=models.CASCADE)
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE)
    quantite_prevue = models.IntegerField()  # Théorique
    quantite_recue = models.IntegerField(default=0)  # Physique réel

# --- COMMANDES CLIENTS ---

class BonCommande(models.Model):
    STATUTS = [
        ('EN_ATTENTE', 'En attente'),
        ('LIVRE', 'Livré / Sortie Stock'),
    ]
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    date_commande = models.DateTimeField(auto_now_add=True)
    statut = models.CharField(max_length=20, choices=STATUTS, default='EN_ATTENTE')

    def finaliser_commande(self):
        if self.statut == 'LIVRE':
            return False

        with transaction.atomic():
            details_commande = ""
            for ligne in self.lignes_commande.all():
                produit = ligne.produit
                produit.stock_actuel -= ligne.quantite
                produit.save()
                details_commande += f"- {produit.designation} : {ligne.quantite} unité(s)\n"
            
            self.statut = 'LIVRE'
            self.save()
            
            # Mail de confirmation au client
            sujet = "Votre commande PharmaFlex est prête"
            message = (
                f"Bonjour {self.client.nom},\n\n"
                f"Nous avons le plaisir de vous informer que votre commande a été validée.\n"
                f"Récapitulatif :\n{details_commande}\n"
                "Vous pouvez passer récupérer vos produits.\n\n"
                "Merci de votre confiance,\nL'équipe Pharmacie."
            )

            send_mail(
                sujet,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [self.client.email],
                fail_silently=False
            )
        return True

    def __str__(self):
        return f"Commande #{self.id} - {self.client.nom}"

class LigneCommande(models.Model):
    commande = models.ForeignKey(BonCommande, related_name='lignes_commande', on_delete=models.CASCADE)
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE)
    quantite = models.IntegerField()