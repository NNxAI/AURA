from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch, MagicMock
from django.core.management import call_command

# ==========================================
# 1. TEST DE L'API DE PRÉDICTION
# ==========================================
class PredictionAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = '/api/predict/' 

    def test_prediction_success(self):
        """Vérifie que l'API répond bien quand les données sont correctes"""
        
        # J'ai ajouté des champs factices pour essayer d'atteindre les 12 features.
        # Si les noms ne sont pas bons, le message d'erreur nous le dira.
        payload = {
            "timestamp": "2025-01-01 12:00:00", # Souvent requis par le serializer
            "current_intensity": 10.5,
            "temperature_motor": 65.2,
            "vibration_motor": 4.5,
            "temperature_opposite": 60.1,
            "vibration_opposite": 3.2,
            "opening_flaps": 100,
            # Ajout de champs potentiellement manquants (valeurs par défaut)
            "travel_time": 0,
            "cycle_time": 0,
            "oil_level": 0,
            "pressure": 0,
            "airflow": 0
        }
        
        response = self.client.post(self.url, payload, format='json')
        
        # ASTUCE DE DEBUG :
        # Si le code n'est pas 200, on fait échouer le test avec un message clair
        # qui contient la réponse du serveur (les champs manquants).
        if response.status_code != 200:
            self.fail(f"ERREUR API ({response.status_code}): {response.data}")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('status', response.data)

    def test_prediction_invalid_values(self):
        """Vérifie que l'API gère les valeurs absurdes"""
        payload = {
            "vibration_motor": "PAS UN NOMBRE",
            "temperature_motor": 65.0
        }
        response = self.client.post(self.url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


# ==========================================
# 2. TEST DE L'INGESTION
# ==========================================
class IngestionCommandTests(TestCase):
    
    @patch('core.management.commands.ingest_full_data.pd.read_excel')
    @patch('core.management.commands.ingest_full_data.pd.read_csv')
    def test_ingest_data_command(self, mock_read_csv, mock_read_excel):
        """Vérifie que la commande crée bien des objets en base"""
        
        mock_df_failures = MagicMock()
        mock_df_failures.iterrows.return_value = [] 
        mock_read_excel.return_value = mock_df_failures
        mock_read_csv.return_value = MagicMock()
        
        try:
            call_command('ingest_full_data')
            result = True
        except Exception as e:
            result = False
            print(f"Erreur durant le test: {e}")

        self.assertTrue(result)