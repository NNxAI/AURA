from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema  # <--- IMPORT IMPORTANT
from .serializers import SensorDataInputSerializer
import joblib
import numpy as np
import os
from django.conf import settings

# Chargement des modèles
MODELS_DIR = os.path.join(settings.BASE_DIR, 'ml_models')
try:
    model = joblib.load(os.path.join(MODELS_DIR, 'aura_model.pkl'))
    scaler = joblib.load(os.path.join(MODELS_DIR, 'aura_scaler.pkl'))
    encoder = joblib.load(os.path.join(MODELS_DIR, 'aura_label_encoder.pkl'))
except:
    model = None

# --- C'EST ICI QUE CA CHANGE ---
@swagger_auto_schema(method='post', request_body=SensorDataInputSerializer)  # <--- LA LIGNE MAGIQUE
@api_view(['POST'])
def predict_status_api(request):
    """
    Prédire l'état de la machine (Normal ou Panne)
    """
    if not model:
        return Response({"error": "Modèle IA non chargé"}, status=500)

    serializer = SensorDataInputSerializer(data=request.data)
    
    if serializer.is_valid():
        data = serializer.validated_data
        
        features = [
            data['current_intensity'],
            data['temperature_motor'],
            data['vibration_motor'],
            data['temperature_opposite'],
            data['vibration_opposite'],
            data['opening_flaps']
        ]
        
        features_array = np.array([features])
        features_scaled = scaler.transform(features_array)
        
        pred_idx = model.predict(features_scaled)[0]
        label = encoder.inverse_transform([pred_idx])[0]
        
        proba = model.predict_proba(features_scaled)[0]
        confidence = round(max(proba) * 100, 2)

        return Response({
            "status": label,
            "confidence": f"{confidence}%",
            "alert": label != "NORMAL"
        }, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)