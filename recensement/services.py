import time
import uuid
import logging
from django.conf import settings

# Mock M-Pesa / Flash / Orange Money etc.
logger = logging.getLogger(__name__)

class SMSService:
    @staticmethod
    def send_sms(phone: str, message: str):
        """
        Simule l'envoi d'un SMS depuis une API tierce.
        """
        logger.info(f"[SMS MOCK] To: {phone} | Message: {message}")
        print(f"[SMS MOCK] To: {phone} | Message: {message}")
        return True

class VerificationService:
    @staticmethod
    def check_ceni_identity(id_number: str) -> bool:
        """
        Simule la vérification auprès de la CENI/ONIP.
        """
        time.sleep(2) # Simule le délai réseau
        # On pourrait ajouter une logique qui rejette certains numéros spécifiques
        return True

    @staticmethod
    def check_dgi_carterose(chassis_number: str) -> bool:
        """
        Simule la vérification auprès de la DGI pour la carte rose.
        """
        time.sleep(1) # Simule le délai
        return True


from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib.colors import black
import qrcode
import os
from io import BytesIO
from django.core.files.base import ContentFile

class PDFGeneratorService:
    @staticmethod
    def generate_recensement_pdf(application):
        """
        Génère un PDF respectant le visuel fourni.
        """
        buffer = BytesIO()
        c = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4
        
        # En-tête
        c.setFont("Helvetica-Bold", 16)
        c.drawCentredString(width / 2.0, height - 50, "VILLE DE KINSHASA")
        c.setFont("Helvetica-Bold", 12)
        c.drawCentredString(width / 2.0, height - 70, "Division Urbaine des Transports")
        
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(width / 2.0, height - 100, f"FICHE DE RECENSEMENT MOTO - {application.fiscal_year}")
        
        # Ligne de séparation
        c.line(50, height - 120, width - 50, height - 120)

        # Corps (Données Propriétaire)
        owner_str = f"Nom / Raison Sociale : {application.vehicle.owner.name}"
        phone_str = f"Téléphone : {application.vehicle.owner.phone}"
        address_str = f"Commune : {application.vehicle.owner.address_commune}"
        
        c.setFont("Helvetica", 11)
        c.drawString(50, height - 150, "INFORMATION PROPRIÉTAIRE :")
        c.drawString(50, height - 170, owner_str)
        c.drawString(50, height - 185, phone_str)
        c.drawString(50, height - 200, address_str)
        
        # Corps (Données Véhicule)
        c.drawString(50, height - 230, "INFORMATION VÉHICULE :")
        c.drawString(50, height - 250, f"Genre : {application.vehicle.genre}")
        c.drawString(50, height - 265, f"Marque : {application.vehicle.brand} | Couleur : {application.vehicle.color}")
        c.drawString(50, height - 280, f"Châssis : {application.vehicle.chassis_number}")
        c.drawString(50, height - 295, f"Moteur : {application.vehicle.engine_number}")
        c.drawString(50, height - 310, f"Plaque : {application.vehicle.plate_number or 'N/A'}")
        c.drawString(50, height - 325, f"Usage : {application.vehicle.usage}")
        
        # Génération du QR Code
        qr_url = f"https://verif-transport-kin.cd/verify/{application.id}"
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(qr_url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Sauvegarde temporaire du QR Code
        qr_path = f"/tmp/qr_{application.id}.png"
        img.save(qr_path)
        
        # Insertion image QR Code
        c.drawImage(qr_path, width - 150, height - 250, width=100, height=100)
        
        # Enregistrement PDF
        c.showPage()
        c.save()
        
        # Nettoyage temporaire
        if os.path.exists(qr_path):
            os.remove(qr_path)

        pdf_binary = buffer.getvalue()
        buffer.close()
        
        # Sauvegarde dans le FileField
        filename = f"fiche_recensement_{application.id}.pdf"
        application.pdf_document.save(filename, ContentFile(pdf_binary), save=True)
        
        return application
