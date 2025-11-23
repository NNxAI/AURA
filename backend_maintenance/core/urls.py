from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import predict_status_api, PersonnelViewSet, AlertLogViewSet

# Création du routeur pour l'équipe et les alertes (CRUD automatique)
router = DefaultRouter()
router.register(r'team', PersonnelViewSet, basename='team')
router.register(r'alerts', AlertLogViewSet, basename='alerts')

urlpatterns = [
    # Route IA
    path('predict/', predict_status_api, name='predict_status'),

    # Routes Équipe et Alertes (incluses via le routeur)
    path('', include(router.urls)),
]