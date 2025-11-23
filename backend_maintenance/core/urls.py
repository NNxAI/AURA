# from django.urls import path
# from rest_framework import permissions
# from drf_yasg.views import get_schema_view
# from drf_yasg import openapi

# # CORRECTION ICI : On enlève ', dashboard' car tu ne l'as pas créé
# from .views import predict_status_api 

# schema_view = get_schema_view(
#    openapi.Info(
#       title="AURA API",
#       default_version='v1',
#       description="Documentation de l'API AURA",
#    ),
#    public=True,
#    permission_classes=(permissions.AllowAny,),
# )

# urlpatterns = [
#     # Ton API
#     path('api/predict/', predict_status_api, name='predict'),
    
#     # La Documentation Swagger
#     path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
# ]

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import predict_status_api, PersonnelViewSet

# Création du routeur pour l'équipe (CRUD automatique)
router = DefaultRouter()
router.register(r'team', PersonnelViewSet, basename='team')

urlpatterns = [
    # Route IA
    path('predict/', predict_status_api, name='predict_status'),

    # Routes Équipe (incluses via le routeur)
    path('', include(router.urls)),
]