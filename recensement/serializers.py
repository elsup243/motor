from rest_framework import serializers
from .models import Owner, Vehicle, Application, Payment

class OwnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Owner
        fields = '__all__'
        read_only_fields = ['id', 'created_at']

class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'owner']

    def validate_chassis_number(self, value):
        # On pourrait ajouter une vérification de la longueur exacte ou du pattern (ex: 17 chars VIN)
        # Mais dans le cas des motos locales de Kinshasa, le format variera.
        if not value:
            raise serializers.ValidationError("Le numéro de châssis est obligatoire.")
        return value.upper()

class ApplicationSubmissionSerializer(serializers.Serializer):
    owner = OwnerSerializer()
    vehicle = VehicleSerializer()
    fiscal_year = serializers.CharField(max_length=4)
    # Les fichiers scannés viendraient ici (pas géré dans le mock)

class ApplicationSerializer(serializers.ModelSerializer):
    vehicle = VehicleSerializer(read_only=True)
    class Meta:
        model = Application
        fields = '__all__'
        read_only_fields = ['id', 'status', 'token', 'pdf_document', 'created_at', 'updated_at']

class PaymentInitiateSerializer(serializers.Serializer):
    application_id = serializers.UUIDField()
    provider = serializers.ChoiceField(choices=['M_PESA', 'ORANGE_MONEY', 'AIRTEL_MONEY'])
    phone_number = serializers.CharField(max_length=20) # Numéro de paiement
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)

class PaymentCallbackSerializer(serializers.Serializer):
    transaction_ref = serializers.CharField(max_length=100)
    status_code = serializers.IntegerField() # ex: 200 = Success
    provider_ref = serializers.CharField(max_length=100, required=False)
