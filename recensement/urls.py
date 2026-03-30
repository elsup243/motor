from django.urls import path
from .views import (
    ApplicationSubmitView,
    ApplicationDetailView,
    PaymentInitiateView,
    PaymentCallbackView
)

urlpatterns = [
    path('applications/', ApplicationSubmitView.as_view(), name='app-submit'),
    path('applications/<uuid:pk>/', ApplicationDetailView.as_view(), name='app-detail'),
    path('payments/initiate/', PaymentInitiateView.as_view(), name='payment-initiate'),
    path('payments/callback/', PaymentCallbackView.as_view(), name='payment-callback'),
]
