import uuid
from rest_framework import views, status, response
from django.shortcuts import get_object_or_404
from django.db import transaction

from .models import Owner, Vehicle, Application, Payment
from .serializers import (
    ApplicationSubmissionSerializer,
    ApplicationSerializer,
    PaymentInitiateSerializer,
    PaymentCallbackSerializer
)
from .tasks import verify_documents_task, generate_pdf_task

class ApplicationSubmitView(views.APIView):
    """
    POST /api/v1/applications/
    Soumet une nouvelle demande de recensement.
    """
    def post(self, request):
        serializer = ApplicationSubmissionSerializer(data=request.data)
        if serializer.is_valid():
            with transaction.atomic():
                owner_data = serializer.validated_data['owner']
                vehicle_data = serializer.validated_data['vehicle']
                fiscal_year = serializer.validated_data['fiscal_year']
                
                # Check ou création de l'owner
                owner, _ = Owner.objects.get_or_create(
                    id_number=owner_data['id_number'],
                    defaults=owner_data
                )
                
                # Check ou création du véhicule
                vehicle, created_vehicle = Vehicle.objects.get_or_create(
                    chassis_number=vehicle_data['chassis_number'],
                    defaults={**vehicle_data, 'owner': owner}
                )
                
                # On bloque si l'auto existe déjà pour la même année fiscale (simplification)
                # Mais puisqu'on a 'vehicle' on crée l'Application
                application, created_app = Application.objects.get_or_create(
                    vehicle=vehicle,
                    fiscal_year=fiscal_year,
                    defaults={'status': 'PENDING'}
                )
                
                # S'il a déjà été traité pour l'exercice
                if not created_app and application.status not in ['REJECTED', 'PENDING']:
                    return response.Response(
                        {"error": "Une demande est déjà en cours ou validée pour ce véhicule et cette année."},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                if application.status == 'REJECTED':
                    application.status = 'PENDING' # Ré-initialisation
                    application.save()

            # Appel Celery Task Async (Vérification identité et véhicule)
            verify_documents_task.delay(application.id)
            
            app_serializer = ApplicationSerializer(application)
            return response.Response({
                "message": "Demande soumise avec succès. En attente de vérification des documents (Mock DGI/CENI).",
                "application": app_serializer.data
            }, status=status.HTTP_201_CREATED)
            
        return response.Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ApplicationDetailView(views.APIView):
    def get(self, request, pk):
        app = get_object_or_404(Application, pk=pk)
        return response.Response(ApplicationSerializer(app).data)


class PaymentInitiateView(views.APIView):
    """
    POST /api/v1/payments/initiate/
    Simule l'initialisation d'un paiement (ex: demande de validation push sur téléphone).
    """
    def post(self, request):
        serializer = PaymentInitiateSerializer(data=request.data)
        if serializer.is_valid():
            app_id = serializer.validated_data['application_id']
            amount = serializer.validated_data['amount']
            provider = serializer.validated_data['provider']
            
            application = get_object_or_404(Application, id=app_id)
            
            if application.status != 'DOCUMENT_VERIFIED':
                return response.Response(
                    {"error": "Impossible de payer, la demande n'est pas au statut DOCUMENT_VERIFIED."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Simulation : on crée un Payment PENDING localement et on génère une réf
            tx_ref = f"TX-{uuid.uuid4().hex[:10].upper()}"
            Payment.objects.create(
                application=application,
                transaction_ref=tx_ref,
                amount=amount,
                provider=provider,
                webhook_status='PENDING'
            )
            
            return response.Response({
                "message": f"Paiement initialisé via {provider}.",
                "transaction_ref": tx_ref,
                "note": "Attente d'un callback webhook sur POST /api/v1/payments/callback/"
            }, status=status.HTTP_200_OK)
            
        return response.Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PaymentCallbackView(views.APIView):
    """
    POST /api/v1/payments/callback/
    Webhook M-pesa ou autre: Met à jour le paiement, change le statut Application et déclenche le PDF.
    """
    def post(self, request):
        serializer = PaymentCallbackSerializer(data=request.data)
        if serializer.is_valid():
            tx_ref = serializer.validated_data['transaction_ref']
            status_code = serializer.validated_data['status_code']
            
            payment = get_object_or_404(Payment, transaction_ref=tx_ref)
            
            # Si le webhook envoie 200 (Success)
            if status_code == 200:
                with transaction.atomic():
                    payment.webhook_status = 'SUCCESS'
                    payment.save()
                    
                    app = payment.application
                    app.status = 'PAID'
                    app.payment_token = tx_ref
                    app.save()
                    
                # Déclenche la génération du PDF localement via task asynchrone
                generate_pdf_task.delay(app.id)

                return response.Response({"message": "Paiement validé. Génération du PDF en cours."})
            else:
                payment.webhook_status = 'FAILED'
                payment.save()
                return response.Response(
                    {"message": "Le paiement a échoué (réponse provider != 200)."}, 
                    status=status.HTTP_400_BAD_REQUEST
                )

        return response.Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
