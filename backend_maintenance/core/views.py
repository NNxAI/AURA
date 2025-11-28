import os
import joblib
import pandas as pd
import numpy as np
from openai import OpenAI
from django.conf import settings
from django.db.models import Q  # <--- IMPORTANT POUR LA RECHERCHE AVANCÉE
from rest_framework import status, viewsets, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from drf_yasg.utils import swagger_auto_schema

# Imports locaux
from .serializers import (
    SensorDataInputSerializer, 
    PersonnelSerializer, 
    TrainingFeedbackSerializer, 
    AlertSerializer
)
from .models import (
    MaintenancePersonnel, 
    TrainingFeedback, 
    SensorData, 
    Alert,
    FailureEvent 
)

# ==========================================
# 1. CHARGEMENT DES MODÈLES
# ==========================================
MODELS_DIR = os.path.join(settings.BASE_DIR, 'core/ml_models')

try:
    model = joblib.load(os.path.join(MODELS_DIR, 'model.pkl'))
    scaler = joblib.load(os.path.join(MODELS_DIR, 'aura_scaler.pkl'))
    encoder = joblib.load(os.path.join(MODELS_DIR, 'aura_label_encoder.pkl'))
    
    features_path = os.path.join(MODELS_DIR, 'aura_features_list.pkl')
    if os.path.exists(features_path):
        model_features = joblib.load(features_path)
    else:
        model_features = []
        
    print(f"✅ Modèles IA chargés. Features attendues: {len(model_features)}")
except Exception as e:
    print(f"⚠️ Erreur chargement modèles : {e}")
    model = None
    model_features = []

# ==========================================
# 2. INTELLIGENCE ARTIFICIELLE (CONTEXT-AWARE RAG)
# ==========================================

def get_historical_context(failure_type, sensor_data):
    """
    RAG INTELLIGENT : Ne cherche pas juste les dernières pannes,
    mais cherche les pannes qui avaient les MÊMES SYMPTÔMES physiques.
    """
    # 1. Définition des Symptômes Actuels
    keywords = []
    
    # Vibration (Mots clés basés sur votre Excel)
    if sensor_data.get('vibration_motor', 0) > 5 or sensor_data.get('vibration_opposite', 0) > 5:
        keywords.extend(['vibration', 'vibrations', 'palier', 'roulement', 'vis', 'serrage'])
        
    # Température
    if sensor_data.get('temperature_motor', 0) > 75 or sensor_data.get('temperature_opposite', 0) > 75:
        keywords.extend(['température', 'chauffe', 'thermique', 'refroidissement'])
        
    # Ampérage / Charge / Process
    if sensor_data.get('current_intensity', 0) < 10: # Sous-charge
        keywords.extend(['courroie', 'accouplement', 'vide'])
    elif sensor_data.get('current_intensity', 0) > 35: # Surcharge
        keywords.extend(['charge', 'blocage', 'encrassement'])

    # Si aucun symptôme critique évident (ex: dérive lente), on cherche des termes génériques
    if not keywords:
        keywords.extend(['bruit', 'anomalie', 'maintenance'])

    # 2. Construction de la requête (OR logic)
    # On cherche : Type MM ET (Description contient mot1 OU mot2 OU mot3...)
    query = Q(failure_type=failure_type) & ~Q(description__exact='') & ~Q(description__isnull=True)
    
    keyword_query = Q()
    for word in keywords:
        keyword_query |= Q(description__icontains=word) # icontains = insensible à la casse
    
    # On combine : Il faut que ce soit le bon type ET que ça parle du bon symptôme
    final_query = query & keyword_query

    # 3. Exécution
    relevant_failures = FailureEvent.objects.filter(final_query).order_by('-start_time')[:3]

    # Fallback : Si on ne trouve rien avec les mots clés, on prend les derniers MM génériques
    if not relevant_failures:
        relevant_failures = FailureEvent.objects.filter(
            failure_type=failure_type
        ).order_by('-start_time')[:2]

    if not relevant_failures:
        return "Aucun historique similaire trouvé."

    # 4. Formatage
    history_text = ""
    for f in relevant_failures:
        clean_desc = f.description.replace('\n', ' ').strip()
        history_text += f"- [{f.start_time.strftime('%Y-%m-%d')}] : {clean_desc}\n"
    
    return history_text

def get_ai_advice(sensor_data, drift_data, confidence, status_label, raw_label):
    """
    Génère un diagnostic expert basé sur les RAW DATA + DRIFTS + HISTORIQUE CIBLÉ.
    """
    OLLAMA_URL = "http://backend_ollama:11434/v1"
    MODEL_NAME = "qwen2.5:1.5b" 

    temp_mot = sensor_data.get('temperature_motor', 0)
    vib_mot = sensor_data.get('vibration_motor', 0)
    intensite = sensor_data.get('current_intensity', 0)

    # Analyse Drifts
    vib_drift = drift_data.get('vibration_motor_drift', 0)
    temp_drift = drift_data.get('temperature_motor_drift', 0)
    
    behavior_desc = []
    if vib_drift > 0.5: behavior_desc.append("Vibration en hausse")
    if temp_drift > 2.0: behavior_desc.append("Surchauffe détectée")
    if temp_mot > 90: behavior_desc.append("TEMPÉRATURE CRITIQUE") 
    if vib_mot > 7: behavior_desc.append("VIBRATION CRITIQUE") 
    
    context_str = ", ".join(behavior_desc) if behavior_desc else "Signaux stables"

    # Récupération de l'historique CIBLÉ sur les symptômes
    historical_context = "N/A"
    if status_label == "ANOMALY":
        # On passe sensor_data pour filtrer par symptôme
        historical_context = get_historical_context(raw_label, sensor_data)

    if status_label == "ANOMALY":
        content = f"""Tu es un Expert Senior en Maintenance chez OCP.
Alerte '{raw_label}' détectée (Confiance: {confidence}%).

--- SYMPTÔMES ACTUELS ---
Données: Temp {temp_mot}°C, Vib {vib_mot}mm/s, Amp {intensite}A.
Tendances: {context_str}.

--- HISTORIQUE DES PANNES SIMILAIRES (Mêmes symptômes) ---
Voici comment nous avons résolu des cas identiques par le passé :
{historical_context}

--- DIAGNOSTIC ---
Utilise l'historique pour être précis. Si l'historique parle de "Palier B" ou "Vis d'appui" pour ces vibrations, cite-le.

Réponds au format :
Observation : [Analyse technique]
Corrélation Historique : [Ce que les pannes précédentes suggèrent]
Action Requise : [L'intervention précise à faire]
"""
    else:
        content = f"""Tu es Coach Maintenance. Machine: Ventilateur Industriel.
Statut: NORMAL. Données: {intensite}A, {temp_mot}°C.
Conseil court maintenance ?"""

    try:
        client = OpenAI(base_url=OLLAMA_URL, api_key="ollama")
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": content}],
            max_tokens=250, 
            temperature=0.1, 
        )
        return response.choices[0].message.content
    except:
        return "Analyse IA indisponible."

# ==========================================
# 3. FEATURE ENGINEERING
# ==========================================
def prepare_features(input_data):
    base_cols = [
        'current_intensity', 'temperature_motor', 'vibration_motor',
        'temperature_opposite', 'vibration_opposite', 'opening_flaps'
    ]
    
    history_qs = SensorData.objects.all().order_by('-timestamp')[:150]
    df = pd.DataFrame(list(history_qs.values(*base_cols)))
    
    if df.empty:
        df = pd.DataFrame(columns=base_cols)
    else:
        df = df.iloc[::-1].reset_index(drop=True)

    current_row = pd.DataFrame([input_data])
    df = pd.concat([df, current_row], ignore_index=True)

    SHORT_WINDOW = 6
    LONG_WINDOW = 144

    final_vector = {k: input_data[k] for k in base_cols}
    drift_info = {}

    for col in ['vibration_motor', 'temperature_motor', 'current_intensity']:
        rolling_short = df[col].rolling(window=SHORT_WINDOW).mean()
        rolling_long = df[col].rolling(window=LONG_WINDOW).mean()
        
        val_short = rolling_short.iloc[-1]
        val_long = rolling_long.iloc[-1]
        
        if pd.isna(val_short): val_short = input_data[col]
        if pd.isna(val_long): val_long = input_data[col]

        drift = val_short - val_long
        
        final_vector[f'{col}_drift'] = drift
        final_vector[f'{col}_short'] = val_short
        drift_info[f'{col}_drift'] = drift

    ordered_values = []
    for feature_name in model_features:
        ordered_values.append(final_vector.get(feature_name, 0))

    return ordered_values, drift_info

# ==========================================
# 4. API PREDICTION
# ==========================================
@swagger_auto_schema(method='post', request_body=SensorDataInputSerializer)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def predict_status_api(request):
    if not model:
        return Response({"error": "Modèle non chargé"}, status=503)

    serializer = SensorDataInputSerializer(data=request.data)
    if serializer.is_valid():
        data = serializer.validated_data
        
        try:
            # --- 0. OFF-LINE CHECK ---
            if data['current_intensity'] < 1.0:
                return Response({
                    "status": "OFFLINE",
                    "type_detail": "STOPPED",
                    "confidence": "100.0%",
                    "alert": False,
                    "ai_diagnosis": "Machine à l'arrêt (Courant nul).",
                    "technician_alert": None
                })

            # --- 0.5 HARD RULES ---
            forced_anomaly = None
            if data['temperature_motor'] > 90 or data['temperature_opposite'] > 90:
                forced_anomaly = "SURCHAUFFE_CRITIQUE"
            elif data['vibration_motor'] > 7.0 or data['vibration_opposite'] > 7.0:
                forced_anomaly = "VIBRATION_EXCESSIVE"
            
            # --- 1. Feature Engineering ---
            features_vector, drift_info = prepare_features(data)
            
            # --- 2. Prédiction ML ---
            if forced_anomaly:
                final_status = "ANOMALY"
                raw_label = forced_anomaly
                confidence = 100.0 
                ai_input_label = forced_anomaly
            else:
                features_scaled = scaler.transform(np.array([features_vector]))
                pred_idx = model.predict(features_scaled)[0]
                raw_label = str(encoder.inverse_transform([pred_idx])[0]).upper()
                
                confidence = 100.0
                if hasattr(model, "predict_proba"):
                    confidence = round(max(model.predict_proba(features_scaled)[0]) * 100, 2)

                final_status = "NORMAL" if raw_label in ["NORMAL", "PROGRAMME"] else "ANOMALY"
                ai_input_label = raw_label

            # --- 3. IA Générative (Avec Historique CIBLÉ) ---
            ai_text = get_ai_advice(data, drift_info, confidence, final_status, ai_input_label)

            # --- 4. Gestion Technicien ---
            assigned_tech = None
            if final_status == "ANOMALY":
                speciality = "MM" if forced_anomaly else raw_label
                
                tech = MaintenancePersonnel.objects.filter(
                    specialization=speciality,
                    available=True
                ).first()

                try:
                    short_reason = ai_text.split("Action Requise :")[1].split('\n')[0].strip()
                except:
                    short_reason = f"Vérification : {raw_label}"

                if tech:
                    assigned_tech = {
                        "found": True,
                        "name": f"{tech.first_name} {tech.last_name}",
                        "phone": tech.phone_number,
                        "message": f"URGENT AURA: {raw_label}. IA: {short_reason[:60]}..."
                    }
                else:
                    assigned_tech = {
                        "found": False,
                        "name": "Non assigné",
                        "message": "Aucun technicien disponible."
                    }
                
                try:
                    Alert.objects.create(
                        asset_id="Ventilateur C-07",
                        temperature=data['temperature_motor'],
                        vibration=data['vibration_motor'],
                        severity='Critical' if (confidence > 80 or forced_anomaly) else 'Warning'
                    )
                except:
                    pass

            return Response({
                "status": final_status,
                "type_detail": raw_label,
                "confidence": f"{confidence}%",
                "alert": final_status != "NORMAL",
                "ai_diagnosis": ai_text,
                "technician_alert": assigned_tech
            })

        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({"error": str(e)}, status=500)

    return Response(serializer.errors, status=400)

# ... (Reste du fichier identique)
class FeedbackSerializer(serializers.Serializer):
    features = serializers.DictField(help_text="JSON capteurs : {'current_intensity': 10, ...}")
    real_label = serializers.CharField(help_text="Le vrai statut (ex: MECANIQUE)")
    comment = serializers.CharField(required=False, help_text="Commentaire optionnel")

@swagger_auto_schema(method='post', request_body=FeedbackSerializer)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_feedback_api(request):
    data = request.data
    try:
        features = data.get('features', {})
        TrainingFeedback.objects.create(
            current_intensity=features.get('current_intensity', 0),
            temperature_motor=features.get('temperature_motor', 0),
            vibration_motor=features.get('vibration_motor', 0),
            temperature_opposite=features.get('temperature_opposite', 0),
            vibration_opposite=features.get('vibration_opposite', 0),
            opening_flaps=features.get('opening_flaps', 0),
            corrected_label=data.get('real_label', 'NORMAL'),
            expert_comment=data.get('comment', '')
        )
        return Response({"message": "Feedback enregistré !"}, status=200)
    except Exception as e:
        return Response({"error": str(e)}, status=400)

class PersonnelViewSet(viewsets.ModelViewSet):
    queryset = MaintenancePersonnel.objects.all().order_by('-created_at')
    serializer_class = PersonnelSerializer
    permission_classes = []

class FeedbackManagementViewSet(viewsets.ModelViewSet):
    queryset = TrainingFeedback.objects.all().order_by('-created_at')
    serializer_class = TrainingFeedbackSerializer
    permission_classes = [IsAuthenticated]

class AlertViewSet(viewsets.ModelViewSet):
    queryset = Alert.objects.all().order_by('-timestamp')
    serializer_class = AlertSerializer
    permission_classes = []