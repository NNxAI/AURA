from django.urls import path, include
from rest_framework.routers import DefaultRouter
# On ajoute live_dashboard_data à la liste des imports
from .views import (
    predict_status_api,
    PersonnelViewSet,
    submit_feedback_api,
    FeedbackManagementViewSet,
    AlertViewSet,
    SensorDataViewSet,
    live_dashboard_data,
)

router = DefaultRouter()
router.register(r'personnel', PersonnelViewSet)
router.register(r'feedbacks', FeedbackManagementViewSet)
router.register(r'alerts', AlertViewSet)
router.register(r'sensors', SensorDataViewSet, basename='sensors')
urlpatterns = [
    # L'IA qui prédit
    path('predict/', predict_status_api, name='predict'),
    
    # LA NOUVELLE ROUTE (Corrigée : on a enlevé "views." devant)
    path('live-data/', live_dashboard_data, name='live_data'),

    path('feedback/', submit_feedback_api, name='feedback'),

    # Routes Équipe (incluses via le routeur)
    path('', include(router.urls)),
] + router.urls