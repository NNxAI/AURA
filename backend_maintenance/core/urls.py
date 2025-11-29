from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    predict_status_api, 
    PersonnelViewSet, 
    submit_feedback_api, 
    FeedbackManagementViewSet, 
    AlertViewSet,
    SensorDataViewSet
)

router = DefaultRouter()
router.register(r'personnel', PersonnelViewSet)
router.register(r'feedbacks', FeedbackManagementViewSet)
router.register(r'alerts', AlertViewSet)
router.register(r'sensors', SensorDataViewSet, basename='sensors')
urlpatterns = [
    # L'IA qui prédit
    path('predict/', predict_status_api, name='predict'),
    
    # # LE NOUVEAU LIEN pour le feedback (Celui qu'il te manquait)
    # path('feedback/', submit_feedback_api, name='feedback'),

	 # Routes Équipe (incluses via le routeur)
    path('', include(router.urls)),
] + router.urls
