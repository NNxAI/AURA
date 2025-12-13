from django.urls import path, include
from rest_framework.routers import DefaultRouter
# On ajoute live_dashboard_data à la liste des imports
from .views import (
    predict_status_api,
    PersonnelViewSet,
    NewFailureEventViewSet,
    FailureEventViewSet,
    AlertViewSet,
    SensorDataViewSet,
    live_dashboard_data,
    chat_api,
    get_report_data,
    all_failures_api,
)
from .views_retrain import validate_alert, trigger_batch_validation
from .views_pending import get_pending_validations

router = DefaultRouter()
router.register(r'personnel', PersonnelViewSet, basename='maintenancepersonnel')
router.register(r'failures', NewFailureEventViewSet, basename='newfailureevent')
router.register(r'historical-failures', FailureEventViewSet, basename='failureevent')
router.register(r'alerts', AlertViewSet, basename='alert')
router.register(r'sensors', SensorDataViewSet, basename='sensors')

urlpatterns = [
    # L'IA qui prédit
    path('predict/', predict_status_api, name='predict'),
    
    # LA NOUVELLE ROUTE (Corrigée : on a enlevé "views." devant)
    path('live-data/', live_dashboard_data, name='live_data'),
    
    # CHATBOT API
    path('chat/', chat_api, name='chat_api'),
    
    # Route pour les données du rapport PDF
    path('report-data/', get_report_data, name='report_data'),
    
    # All failures (combined historical + manual)
    path('all-failures/', all_failures_api, name='all_failures'),
    
    # RETRAINING ENDPOINTS
    path('alerts/<int:alert_id>/validate/', validate_alert, name='validate_alert'),
    path('alerts/validate-batch/', trigger_batch_validation, name='validate_batch'),
    path('alerts/pending-validation/', get_pending_validations, name='pending_validation'),

    # Routes Équipe (incluses via le routeur)
    path('', include(router.urls)),
]