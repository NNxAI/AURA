import os
import joblib
import numpy as np
from openai import OpenAI
from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema
from .serializers import SensorDataInputSerializer

# ==========================================
# 1. CHARGEMENT DES MODÈLES (Random Forest)
# ==========================================
MODELS_DIR = os.path.join(settings.BASE_DIR, 'core/ml_models')

try:
    model = joblib.load(os.path.join(MODELS_DIR, 'model.pkl'))
    scaler = joblib.load(os.path.join(MODELS_DIR, 'aura_scaler.pkl'))
    encoder = joblib.load(os.path.join(MODELS_DIR, 'aura_label_encoder.pkl'))
    print(f"✅ Modèles IA chargés avec succès.")
except Exception as e:
    print(f"⚠️ Erreur chargement modèles : {e}")
    model = None

# ==========================================
# 2. FONCTION INTELLIGENTE (LLM)
# ==========================================
def get_ai_advice(sensor_data, confidence, status_label):
    """
    Appelle OpenAI, mais bascule sur une réponse SIMULÉE si le quota est dépassé (Erreur 429).
    """
    api_key = os.environ.get('OPENAI_API_KEY')
    
    # Définition des prompts (comme avant)
    if status_label == "ANOMALY":
        prompt = f"Expert Maintenance: ALERTE PANNE (Confiance {confidence}%). Données: {sensor_data}. Diagnostique et donne 3 actions."
    else:
        prompt = f"Eco-Coach: Machine stable. Données: {sensor_data}. Conseil optimisation énergétique ?"

    # Tentative d'appel réel
    try:
        if not api_key: raise Exception("Pas de clé API")
            
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Tu es un assistant industriel expert."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=200,
            temperature=0.7
        )
        return response.choices[0].message.content

    except Exception as e:
        error_msg = str(e)
        # Si c'est une erreur de quota (429) ou de clé, on génère une fausse réponse réaliste pour la démo
        if "429" in error_msg or "quota" in error_msg or "key" in error_msg:
            if status_label == "ANOMALY":
                return (
                    "🔴 DIAGNOSTIC IA (Simulé) : Surchauffe critique détectée sur l'axe moteur.\n"
                    "Actions recommandées :\n"
                    "1. Arrêt d'urgence immédiat.\n"
                    "2. Vérifier la lubrification des roulements.\n"
                    "3. Contrôler l'alignement de l'arbre."
                )
            else:
                return (
                    "🌿 CONSEIL ÉCO-COACH (Simulé) : Les paramètres sont nominaux.\n"
                    "Optimisation : La température est basse, vous pouvez réduire l'ouverture des volets de 10% pour économiser l'énergie de ventilation."
                )
        
        # Vraie erreur technique
        return f"Erreur système IA : {error_msg}"

# ==========================================
# 3. API PREDICTION
# ==========================================
@swagger_auto_schema(method='post', request_body=SensorDataInputSerializer)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def predict_status_api(request):
    
    # Vérif si modèle chargé
    if not model:
        return Response({"error": "Modèles ML non chargés"}, status=503)

    serializer = SensorDataInputSerializer(data=request.data)
    
    if serializer.is_valid():
        data = serializer.validated_data
        
        # A. Préparation Données
        features = [
            data['current_intensity'], data['temperature_motor'], 
            data['vibration_motor'], data['temperature_opposite'], 
            data['vibration_opposite'], data['opening_flaps']
        ]
        
        # B. Prédiction Random Forest (Maths)
        try:
            features_scaled = scaler.transform(np.array([features]))
            pred_idx = model.predict(features_scaled)[0]
            raw_label = encoder.inverse_transform([pred_idx])[0]
            
            # Confiance
            if hasattr(model, "predict_proba"):
                confidence = round(max(model.predict_proba(features_scaled)[0]) * 100, 2)
            else:
                confidence = 100.0

            # Statut Binaire
            final_status = "NORMAL" if str(raw_label).upper() == "NORMAL" else "ANOMALY"
            
            # C. Appel IA (Langage)
            ai_text = get_ai_advice(data, confidence, final_status)

            # D. Réponse Finale
            return Response({
                "status": final_status,
                "confidence": f"{confidence}%",
                "alert": final_status != "NORMAL",
                "ai_diagnosis": ai_text
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"error": str(e)}, status=500)
    
    return Response(serializer.errors, status=400)