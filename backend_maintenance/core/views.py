import os
import joblib
import pandas as pd
import numpy as np
from openai import OpenAI
from django.conf import settings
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
    Alert
)

# ==========================================
# 1. CHARGEMENT DES MODÈLES
# ==========================================
MODELS_DIR = os.path.join(settings.BASE_DIR, 'core/ml_models')

try:
    model = joblib.load(os.path.join(MODELS_DIR, 'model.pkl'))
    scaler = joblib.load(os.path.join(MODELS_DIR, 'aura_scaler.pkl'))
    encoder = joblib.load(os.path.join(MODELS_DIR, 'aura_label_encoder.pkl'))
    
    # On charge la liste des features pour être sûr de l'ordre
    # (Créé lors de l'entraînement optimisé)
    features_path = os.path.join(MODELS_DIR, 'aura_features_list.pkl')
    if os.path.exists(features_path):
        model_features = joblib.load(features_path)
    else:
        # Fallback si le fichier n'existe pas encore (anciens modèles)
        model_features = [
            'current_intensity', 'temperature_motor', 'vibration_motor',
            'temperature_opposite', 'vibration_opposite', 'opening_flaps'
        ]
        
    print(f"✅ Modèles IA chargés. Features attendues: {len(model_features)}")
except Exception as e:
    print(f"⚠️ Erreur chargement modèles : {e}")
    model = None
    model_features = []

# ==========================================
# 2. INTELLIGENCE ARTIFICIELLE (OLLAMA)
# ==========================================
def get_ai_advice(sensor_data, confidence, status_label, raw_label):
    """
    Génère le conseil textuel via LLM.
    """
    OLLAMA_URL = "http://backend_ollama:11434/v1"
    MODEL_NAME = "qwen2.5:1.5b"

    intensite = sensor_data.get('current_intensity', 0)
    temp_mot = sensor_data.get('temperature_motor', 0)
    vib_mot = sensor_data.get('vibration_motor', 0)
    temp_opp = sensor_data.get('temperature_opposite', 0)
    vib_opp = sensor_data.get('vibration_opposite', 0)
    volets = sensor_data.get('opening_flaps', 0)

    # Contexte physique pour le LLM
    context_note = ""
    if vib_mot > 7: context_note += "Vibration Moteur Critique (>7mm/s). "
    if temp_mot > 85: context_note += "Surchauffe Moteur (>85°C). "
    
    formatted_data = (
        f"Moteur: {temp_mot}°C, {vib_mot} mm/s\n"
        f"Opposé: {temp_opp}°C, {vib_opp} mm/s\n"
        f"Process: {intensite} A, Volets {volets}%"
    )

    if status_label == "ANOMALY":
        content = f"""Rôle: Expert Maintenance OCP.
Alerte: {raw_label} (Confiance {confidence}%).
Données: {formatted_data}
Notes: {context_note}

Analyse la cause probable (ex: désalignement, roulement, surcharge) et donne une action immédiate.
Réponds en français, format court: "Diagnostic: ... Action: ..."
"""
    else:
        content = f"""Rôle: Coach Énergie OCP.
Machine Ventilateur. Données: {formatted_data}.
Le statut est NORMAL. Donne un conseil d'optimisation énergétique bref (1 phrase).
"""

    try:
        client = OpenAI(base_url=OLLAMA_URL, api_key="ollama")
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": content}],
            max_tokens=120,
            temperature=0.1
        )
        return response.choices[0].message.content
    except:
        return "Analyse IA indisponible."

# ==========================================
# 3. FONCTION DE CALCUL (FEATURE ENGINEERING)
# ==========================================
def prepare_features(input_data):
    """
    Récupère l'historique et calcule les Drifts pour correspondre au modèle.
    """
    base_cols = [
        'current_intensity', 'temperature_motor', 'vibration_motor',
        'temperature_opposite', 'vibration_opposite', 'opening_flaps'
    ]
    
    # 1. On récupère les 150 dernières lignes de l'historique
    history_qs = SensorData.objects.all().order_by('-timestamp')[:150]
    df = pd.DataFrame(list(history_qs.values(*base_cols)))
    
    # Si pas assez d'historique, on crée un dataframe vide
    if df.empty:
        df = pd.DataFrame(columns=base_cols)
    else:
        # L'ORM trie par DESC, pandas a besoin de ASC pour le rolling
        df = df.iloc[::-1].reset_index(drop=True)

    # 2. On ajoute la donnée actuelle à la fin du DataFrame
    # (On convertit l'input dict en DataFrame d'une ligne)
    current_row = pd.DataFrame([input_data])
    df = pd.concat([df, current_row], ignore_index=True)

    # 3. Calculs mathématiques (EXACTEMENT comme dans train_model.py)
    SHORT_WINDOW = 6
    LONG_WINDOW = 144

    # On prépare le dictionnaire de résultat
    # On commence par copier les valeurs brutes
    final_vector = {k: input_data[k] for k in base_cols}

    for col in ['vibration_motor', 'temperature_motor', 'current_intensity']:
        # Calcul des moyennes glissantes
        rolling_short = df[col].rolling(window=SHORT_WINDOW).mean()
        rolling_long = df[col].rolling(window=LONG_WINDOW).mean()
        
        # On prend la toute dernière valeur (celle qu'on vient d'ajouter)
        val_short = rolling_short.iloc[-1]
        val_long = rolling_long.iloc[-1]
        
        # Gestion du "Cold Start" (si pas assez d'historique, drift = 0)
        if pd.isna(val_short): val_short = input_data[col]
        if pd.isna(val_long): val_long = input_data[col]

        drift = val_short - val_long
        
        final_vector[f'{col}_drift'] = drift
        final_vector[f'{col}_short'] = val_short

    # 4. On remet tout dans le bon ordre pour le modèle
    ordered_values = []
    for feature_name in model_features:
        # get(feature, 0) renvoie 0 si la colonne n'existe pas (sécurité)
        ordered_values.append(final_vector.get(feature_name, 0))

    return ordered_values

# ==========================================
# 4. API PREDICTION
# ==========================================
@swagger_auto_schema(method='post', request_body=SensorDataInputSerializer)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def predict_status_api(request):
    if not model:
        return Response({"error": "Modèle en cours de maintenance"}, status=503)

    serializer = SensorDataInputSerializer(data=request.data)
    if serializer.is_valid():
        data = serializer.validated_data
        
        try:
            # 1. Feature Engineering (Calcul des tendances)
            features_vector = prepare_features(data)
            
            # 2. Prédiction
            features_scaled = scaler.transform(np.array([features_vector]))
            pred_idx = model.predict(features_scaled)[0]
            raw_label = str(encoder.inverse_transform([pred_idx])[0]).upper()
            
            confidence = 100.0
            if hasattr(model, "predict_proba"):
                # On prend la proba de la classe prédite
                confidence = round(max(model.predict_proba(features_scaled)[0]) * 100, 2)

            # Logique métier : MM est une anomalie, NORMAL est normal
            final_status = "NORMAL" if raw_label == "NORMAL" else "ANOMALY"
            
            # 3. IA Générative (Conseil)
            ai_text = get_ai_advice(data, confidence, final_status, raw_label)

            # 4. Gestion Technicien & Alerte (Seulement si Anomalie)
            assigned_tech = None
            
            if final_status == "ANOMALY":
                # Recherche d'un technicien compétent (MM ou autre)
                speciality = raw_label # Dans votre cas, c'est direct "MM"
                
                tech = MaintenancePersonnel.objects.filter(
                    specialization=speciality,
                    available=True
                ).first()

                if tech:
                    assigned_tech = {
                        "found": True,
                        "name": f"{tech.first_name} {tech.last_name}",
                        "phone": tech.phone_number,
                        "message": f"AURA: Panne {raw_label} détectée sur C-07. Confiance {confidence}%."
                    }
                else:
                    # Fallback si pas de spécialiste trouvé
                    assigned_tech = {
                        "found": False,
                        "name": "Non assigné",
                        "message": "Aucun technicien disponible."
                    }
                
                # Création de l'alerte en base
                try:
                    Alert.objects.create(
                        asset_id="Ventilateur C-07",
                        temperature=data['temperature_motor'],
                        vibration=data['vibration_motor'],
                        severity='Critical' if confidence > 80 else 'Warning'
                    )
                except Exception as db_err:
                    print(f"Erreur création alerte: {db_err}")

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

# ==========================================
# 5. AUTRES VUES (Feedback, CRUD)
# ==========================================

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
    permission_classes = [] # Ou IsAuthenticated selon vos besoins

class FeedbackManagementViewSet(viewsets.ModelViewSet):
    queryset = TrainingFeedback.objects.all().order_by('-created_at')
    serializer_class = TrainingFeedbackSerializer
    permission_classes = [IsAuthenticated]

class AlertViewSet(viewsets.ModelViewSet):
    queryset = Alert.objects.all().order_by('-timestamp')
    serializer_class = AlertSerializer
    permission_classes = []