import logging
from celery import shared_task
from django.db import transaction
from .models import Application
from .services import VerificationService, PDFGeneratorService, SMSService

logger = logging.getLogger(__name__)

@shared_task
def verify_documents_task(application_id):
    """
    Vérifie l'identité du propriétaire et les détails du véhicule de manière asynchrone.
    """
    try:
        application = Application.objects.get(id=application_id)
        
        if application.status != 'PENDING':
            logger.warning(f"Application {application_id} n'est pas en PENDING.")
            return

        ceni_ok = VerificationService.check_ceni_identity(application.vehicle.owner.id_number)
        dgi_ok = VerificationService.check_dgi_carterose(application.vehicle.chassis_number)

        with transaction.atomic():
            if ceni_ok and dgi_ok:
                application.status = 'DOCUMENT_VERIFIED'
                application.save()
                
                # Notification SMS (Mock)
                msg = f"Vos documents pour le châssis {application.vehicle.chassis_number} sont validés. Veuillez procéder au paiement."
                SMSService.send_sms(application.vehicle.owner.phone, msg)
                
                logger.info(f"Documents verified for app {application_id}")
            else:
                application.status = 'REJECTED'
                application.save()
                
                msg = f"Vos documents pour le châssis {application.vehicle.chassis_number} ont été rejetés par la CENI ou DGI."
                SMSService.send_sms(application.vehicle.owner.phone, msg)
                logger.warning(f"Documents rejected for app {application_id}")
                
    except Application.DoesNotExist:
        logger.error(f"Application {application_id} introuvable.")
    except Exception as e:
        logger.error(f"Erreur lors de la vérification de app {application_id}: {str(e)}")


@shared_task
def generate_pdf_task(application_id):
    """
    Génère le PDF de l'autorisation de manière asynchrone après paiement.
    """
    try:
        application = Application.objects.get(id=application_id)
        
        if application.status != 'PAID':
            logger.warning(f"Application {application_id} n'est pas PAID. Génération PDF ignorée.")
            return
            
        # Génération du PDF
        PDFGeneratorService.generate_recensement_pdf(application)
        
        # Mise à jour du statut
        application.status = 'ISSUED'
        application.save()
        
        # Notification SMS
        msg = f"Votre paiement a été validé. Fiche de recensement émise. Vérifiez votre compte."
        SMSService.send_sms(application.vehicle.owner.phone, msg)
        logger.info(f"PDF Generated & Status ISSUED for app {application_id}")
        
    except Application.DoesNotExist:
        logger.error(f"Application {application_id} introuvable.")
    except Exception as e:
        logger.error(f"Erreur de génération PDF pour {application_id} : {str(e)}")
