from django.contrib import admin
from .models import Owner, Vehicle, Application, Payment

@admin.register(Owner)
class OwnerAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'address_commune', 'id_number')
    search_fields = ('name', 'phone', 'id_number')
    list_filter = ('address_commune', 'id_type')
    # Optimisation pour 10 000+
    show_full_result_count = False

@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('chassis_number', 'genre', 'brand', 'usage', 'owner')
    search_fields = ('chassis_number', 'engine_number', 'plate_number', 'owner__name')
    list_filter = ('genre', 'usage', 'brand')
    raw_id_fields = ('owner',) # Améliore la vitesse du formulaire
    show_full_result_count = False

@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('id', 'vehicle', 'status', 'fiscal_year', 'created_at')
    list_filter = ('status', 'fiscal_year', 'vehicle__owner__address_commune')
    search_fields = ('id', 'vehicle__chassis_number', 'payment_token')
    date_hierarchy = 'created_at'
    list_select_related = ('vehicle', 'vehicle__owner') # Moins de hits DB
    readonly_fields = ('created_at', 'updated_at')

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('transaction_ref', 'application', 'amount', 'provider', 'webhook_status', 'created_at')
    list_filter = ('provider', 'webhook_status')
    search_fields = ('transaction_ref', 'application__id')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
