# from django.urls import path, include
# from rest_framework.routers import DefaultRouter
# from .views import predict_status_api, PersonnelViewSet, submit_feedback_api, FeedbackManagementViewSet, AlertViewSet
# from .views import predict_status_api, PersonnelViewSet, submit_feedback_api

# router = DefaultRouter()
# router.register(r'personnel', PersonnelViewSet)
# router.register(r'feedbacks', FeedbackManagementViewSet)
# router.register(r'alerts', AlertViewSet)
# urlpatterns = [
#     # L'IA qui prédit
#     path('predict/', predict_status_api, name='predict'),
    
#     # # LE NOUVEAU LIEN pour le feedback (Celui qu'il te manquait)
#     # path('feedback/', submit_feedback_api, name='feedback'),

# 	 # Routes Équipe (incluses via le routeur)
#     path('', include(router.urls)),
# ] + router.urls



# path('live-data/', views.live_dashboard_data, name='live_data'),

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
    chat_api,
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
    
    # CHATBOT API
    path('chat/', chat_api, name='chat_api'),

    # Routes Équipe (incluses via le routeur)
    path('', include(router.urls)),
] + router.urls