import os
import json
import csv
import pandas as pd
import traceback
from django.core.management.base import BaseCommand
from django.utils import timezone
from tqdm import tqdm
from core.models import SensorData, FailureEvent

class Command(BaseCommand):
    help = 'Ingestion des données de maintenance (Modèle Complet avec 6 champs)'

    def add_arguments(self, parser):
        parser.add_argument('--mapping', type=str, default='tags_mapping.json')
        parser.add_argument('--sensors', type=str, default='Dataframemin.csv')
        parser.add_argument('--failures', type=str, default='Suivi_des_arrets.xlsx')

    def handle(self, *args, **options):
        self.stdout.write(">>> Démarrage de l'ingestion...")
        mapping = self.load_mapping(options['mapping'])
        self.ingest_failures(options['failures'])
        self.ingest_sensors(options['sensors'], mapping)

    def load_mapping(self, path):
        if not os.path.exists(path):
            self.stdout.write(self.style.WARNING(f"Mapping introuvable: {path}"))
            return {}
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Erreur lecture mapping: {e}"))
            return {}

    def ingest_failures(self, path):
        if not os.path.exists(path):
            self.stdout.write(self.style.WARNING(f"Fichier pannes introuvable : {path}"))
            return
        
        self.stdout.write(f"--- Lecture Pannes: {path}")
        try:
            df = pd.read_excel(path)
            
            # Print column names to help debug if it fails
            # print(f"Colonnes trouvées dans Excel : {df.columns.tolist()}")

            col_map = {
                'Date de debut': 'start_time',
                'Date de fin': 'end_time', 
                "Type d'arret": 'failure_type', 
                'Déscription': 'description'
            }
            df.rename(columns=col_map, inplace=True)

            events = []
            for _, row in df.iterrows():
                start = pd.to_datetime(row.get('start_time'))
                end = pd.to_datetime(row.get('end_time'))
                
                if pd.isna(start): continue

                if timezone.is_naive(start): start = timezone.make_aware(start)
                if pd.notnull(end) and timezone.is_naive(end): end = timezone.make_aware(end)
                if pd.isna(end): end = None

                # RAW PARSING: We take exactly what is in the Excel
                raw_type = str(row.get('failure_type', 'AUTRE')).strip().upper()
                
                # Handling 'nan' string if pandas read an empty cell as string
                if raw_type == 'NAN' or raw_type == 'NAT':
                    raw_type = 'AUTRE'

                events.append(FailureEvent(
                    start_time=start,
                    end_time=end,
                    failure_type=raw_type, # MM, PROGRAMME, EXTERNE...
                    description=row.get('description', '')
                ))
            
            # Clear old events to avoid duplicates during re-ingestion
            FailureEvent.objects.all().delete()
            FailureEvent.objects.bulk_create(events)
            self.stdout.write(self.style.SUCCESS(f"--- {len(events)} pannes importées (Raw types)."))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Erreur Pannes: {e}"))
            import traceback
            traceback.print_exc()

    def ingest_sensors(self, path, mapping):
        if not os.path.exists(path):
            self.stdout.write(self.style.ERROR(f"Fichier capteurs introuvable : {path}"))
            return
        
        self.stdout.write(f"--- Lecture Capteurs: {path}")
        chunksize = 10000
        total_imported = 0

        # Liste des colonnes brutes (Codes Tags) pour forcer l'alignement
        forced_columns_raw = [
            "Date", 
            "307II546",   # Ampérage
            "307TI178A",  # Temp Opposé
            "307TI178B",  # Temp Moteur
            "307VI746A",  # Vib Opposé
            "307VI746B",  # Vib Moteur
            "307ZI717"    # Volets
        ]

        # Liste des champs de ton nouveau modèle Django
        numeric_model_fields = [
            'current_intensity', 
            'temperature_motor', 'vibration_motor',
            'temperature_opposite', 'vibration_opposite',
            'opening_flaps'
        ]

        try:
            # Lecture robuste (ignore les guillemets et force les noms de colonnes)
            with pd.read_csv(path, chunksize=chunksize, 
                             names=forced_columns_raw, # On impose les noms bruts
                             header=0,                 # On saute la ligne d'en-tête corrompue
                             na_values=['No Data', 'no data', 'Bad', 'bad'], 
                             on_bad_lines='skip', 
                             engine='python',
                             quoting=csv.QUOTE_NONE) as reader:
                
                for chunk in tqdm(reader, desc="Traitement des blocs"):
                    
                    # 1. Nettoyage des guillemets (String Cleanup)
                    for col in chunk.columns:
                        if chunk[col].dtype == object:
                            chunk[col] = chunk[col].astype(str).str.replace('"', '').str.strip()

                    # 2. Application du Mapping (Code Tag -> Nom Champ Django)
                    chunk.rename(columns=mapping, inplace=True)
                    
                    # 3. Gestion de la Date
                    time_col = 'Timestamp' if 'Timestamp' in chunk.columns else chunk.columns[0]
                    chunk[time_col] = pd.to_datetime(chunk[time_col], dayfirst=True, errors='coerce')

                    # 4. Conversion Numérique pour TOUS les nouveaux champs
                    for col in numeric_model_fields:
                        if col in chunk.columns:
                            chunk[col] = pd.to_numeric(chunk[col], errors='coerce')

                    objs = []
                    records = chunk.to_dict('records')
                    
                    for record in records:
                        ts = record.pop(time_col)
                        if pd.isna(ts): continue
                        if timezone.is_naive(ts): ts = timezone.make_aware(ts)

                        # Construction propre du dictionnaire pour le Modèle
                        data_dict = {'timestamp': ts}

                        # On remplit les 6 champs explicites
                        for field in numeric_model_fields:
                            val = record.get(field)
                            # Si c'est un nombre valide on le garde, sinon None (NULL)
                            data_dict[field] = val if pd.notnull(val) else None

                        # Tout ce qui n'est PAS un champ connu va dans extra_data
                        # (Cela inclut les colonnes qui n'auraient pas été mappées)
                        extra = {k: val for k, val in record.items() 
                                 if k not in numeric_model_fields and pd.notnull(val)}
                        
                        data_dict['extra_data'] = extra

                        objs.append(SensorData(**data_dict))
                    
                    SensorData.objects.bulk_create(objs, ignore_conflicts=True)
                    total_imported += len(objs)

        except csv.Error:
            pass # Fin de fichier brutale gérée
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Erreur : {e}"))
            traceback.print_exc()
            
        self.stdout.write(self.style.SUCCESS(f"--- Terminé: {total_imported} lignes capteurs importées."))