"""
ENDPOINT SUPPLÉMENTAIRE: LISTE DES ALERTES À VALIDER
======================================================
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from core.models import Alert, NewFailureEvent
from core.serializers import AlertSerializer


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_pending_validations(request):
    """
    Retourne la liste des alertes critiques en attente de validation
    
    GET /api/alerts/pending-validation/
    """
    pending_alerts = Alert.objects.filter(
        severity='Critical',
        status='pending'
    ).order_by('-timestamp')[:20]  # Les 20 plus récentes
    
    # Statistiques
    total_pending = Alert.objects.filter(severity='Critical', status='pending').count()
    total_validated = Alert.objects.filter(status='validated').count()
    total_rejected = Alert.objects.filter(status='rejected').count()
    
    # Pannes manuelles en attente d'intégration
    pending_retraining = NewFailureEvent.objects.filter(
        source='manual_validation',
        integrated_in_training=False
    ).count()
    
    serializer = AlertSerializer(pending_alerts, many=True)
    
    return Response({
        "pending_alerts": serializer.data,
        "stats": {
            "total_pending": total_pending,
            "total_validated": total_validated,
            "total_rejected": total_rejected,
            "pending_retraining": pending_retraining,
            "retraining_threshold": 5
        }
    })
