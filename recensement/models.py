import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _

class Owner(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Nom / Raison sociale"), max_length=255)
    phone = models.CharField(_("Téléphone"), max_length=20, unique=True)
    address_number = models.CharField(_("N°"), max_length=20, blank=True)
    address_avenue = models.CharField(_("Avenue"), max_length=100, blank=True)
    address_quartier = models.CharField(_("Quartier"), max_length=100, blank=True)
    address_commune = models.CharField(_("Commune"), max_length=100)
    
    PIECE_CHOICES = (
        ('CARTE_ELECTEUR', 'Carte d\'Électeur'),
        ('PASSEPORT', 'Passeport'),
        ('AUTRE', 'Autre')
    )
    id_type = models.CharField(_("Type de pièce"), max_length=20, choices=PIECE_CHOICES)
    id_number = models.CharField(_("Numéro de pièce"), max_length=100, unique=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.phone})"


class Vehicle(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(Owner, on_delete=models.CASCADE, related_name='vehicles')
    
    GENRE_CHOICES = (
        ('MOTORCYCLE', 'Moto'),
        ('TRICYCLE', 'Tricycle'),
    )
    genre = models.CharField(_("Genre"), max_length=20, choices=GENRE_CHOICES)
    brand = models.CharField(_("Marque"), max_length=100)
    color = models.CharField(_("Couleur"), max_length=50)
    chassis_number = models.CharField(_("Numéro Châssis"), max_length=100, unique=True)
    engine_number = models.CharField(_("Numéro Moteur"), max_length=100)
    fiscal_power = models.CharField(_("Puissance Fiscale"), max_length=20, blank=True)
    plate_number = models.CharField(_("Numéro Plaque"), max_length=50, blank=True, null=True)
    
    USAGE_CHOICES = (
        ('TAXI', 'Taxi'),
        ('PERSONNEL', 'Personnel'),
        ('AUTRES', 'Autres')
    )
    usage = models.CharField(_("Usage"), max_length=20, choices=USAGE_CHOICES)
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.plate_number or 'Sans plaque'} - {self.chassis_number}"


class Application(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    vehicle = models.OneToOneField(Vehicle, on_delete=models.CASCADE, related_name='application')
    
    STATUS_CHOICES = (
        ('PENDING', 'En attente'),
        ('DOCUMENT_VERIFIED', 'Documents Vérifiés'),
        ('PAID', 'Payé'),
        ('ISSUED', 'Délivré'),
        ('REJECTED', 'Rejeté')
    )
    status = models.CharField(_("Statut"), max_length=20, choices=STATUS_CHOICES, default='PENDING')
    fiscal_year = models.CharField(_("Exercice fiscal"), max_length=4)
    payment_token = models.CharField(_("Token de paiement"), max_length=255, blank=True, null=True)
    pdf_document = models.FileField(_("Document PDF"), upload_to='recensements_pdfs/', blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"App {self.id} - {self.status}"


class Payment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='payments')
    transaction_ref = models.CharField(_("Référence transaction"), max_length=100, unique=True)
    amount = models.DecimalField(_("Montant"), max_digits=10, decimal_places=2)
    provider = models.CharField(_("Fournisseur"), max_length=50) # ex: Orange Money, M-Pesa
    webhook_status = models.CharField(_("Statut Webhook"), max_length=50, default='PENDING')
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Pay {self.transaction_ref} - {self.amount}"
