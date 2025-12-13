import os
import json
import csv
import pandas as pd
import traceback
import datetime
from django.core.management.base import BaseCommand
from django.utils import timezone
from tqdm import tqdm
from core.models import SensorData, FailureEvent
from core.utils.data_cleaning import SensorDataCleaner

class Command(BaseCommand):
    help = 'Ingestion des données de maintenance (Modèle Complet)'

    def add_arguments(self, parser):
        parser.add_argument('--mapping', type=str, default='tags_mapping.json')
        parser.add_argument('--sensors', type=str, default='Dataframemin.csv')
        parser.add_argument('--failures', type=str, default='Suivi_des_arrets.xlsx')

    def handle(self, *args, **options):
        self.stdout.write(">>> Démarrage de l'ingestion...")
        mapping = self.load_mapping(options['mapping'])
        self.ingest_failures(options['failures'])
        self.ingest_sensors(options['sensors'], mapping)
        self.stdout.write(self.style.SUCCESS("\n✅ Ingestion terminée avec nettoyage strict."))

    def load_mapping(self, path):
        if not os.path.exists(path):
            return {}
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except:
            return {}

    def merge_date_time(self, date_val, time_val):
        """
        Fusionne une colonne Date et une colonne Heure (Excel).
        Gère les formats datetime.time, string, ou NaN.
        """
        if pd.isna(date_val):
            return None
        
        # 1. Convertir la partie Date
        d = pd.to_datetime(date_val).date()
        
        # 2. Convertir la partie Heure
        t = datetime.time(0, 0, 0) # Par défaut minuit
        
        if pd.notnull(time_val):
            if isinstance(time_val, datetime.time):
                t = time_val
            elif isinstance(time_val, str):
                try:
                    # Essayer de parser "21:00" ou "21:00:00"
                    t = pd.to_datetime(time_val, format='%H:%M:%S').time()
                except:
                    try:
                        t = pd.to_datetime(time_val, format='%H:%M').time()
                    except:
                        pass # On garde minuit si format inconnu
        
        # 3. Combiner
        dt = datetime.datetime.combine(d, t)
        
        # 4. Ajouter la Timezone Django
        return timezone.make_aware(dt)

    def ingest_failures(self, path):
        if not os.path.exists(path):
            self.stdout.write(self.style.WARNING(f"Fichier pannes introuvable : {path}"))
            return
        
        self.stdout.write(f"--- Lecture Pannes: {path}")
        try:
            # On lit le fichier Excel
            df = pd.read_excel(path)
            
            # Mapping basé sur ton screenshot
            col_map = {
                'Date de debut': 'date_start',
                'Heure de debut': 'time_start',
                'Date de fin': 'date_end',
                'Heure de fin': 'time_end',
                "Type d'arret": 'failure_type', 
                'Déscription': 'description'
            }
            # On renomme pour manipuler plus facilement
            df.rename(columns=col_map, inplace=True)

            events = []
            excluded_count = 0
            cleaner = SensorDataCleaner(verbose=False)
            
            for _, row in df.iterrows():
                # 1. Construction Start Datetime
                start_dt = self.merge_date_time(row.get('date_start'), row.get('time_start'))
                
                # 2. Construction End Datetime
                end_dt = self.merge_date_time(row.get('date_end'), row.get('time_end'))

                if not start_dt:
                    continue # On saute si pas de date de début

                # 3. Récupération Raw du type (MM, PROGRAMME...)
                raw_type = str(row.get('failure_type', 'AUTRE')).strip().upper()
                if raw_type in ['NAN', 'NAT', 'NONE']:
                    raw_type = 'AUTRE'
                
                # 🔥 NOUVEAU: Filtrage des pannes non pertinentes
                if raw_type in cleaner.IRRELEVANT_FAILURE_TYPES:
                    excluded_count += 1
                    continue

                events.append(FailureEvent(
                    start_time=start_dt,
                    end_time=end_dt,
                    failure_type=raw_type,
                    description=row.get('description', '')
                ))
            
            # Nettoyage avant insertion pour éviter les doublons lors des tests
            FailureEvent.objects.all().delete()
            FailureEvent.objects.bulk_create(events)
            self.stdout.write(self.style.SUCCESS(f"--- {len(events)} pannes pertinentes importées."))
            if excluded_count > 0:
                self.stdout.write(self.style.WARNING(f"    ⛔ {excluded_count} pannes non pertinentes exclues (PROGRAMME, etc.)"))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Erreur Pannes: {e}"))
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
            
            # 🔥 NOUVEAU: Nettoyage post-ingestion
            self.stdout.write("\n--- Nettoyage des données ingérées...")
            self.clean_ingested_data()

        except csv.Error:
            pass # Fin de fichier brutale gérée
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Erreur : {e}"))
            traceback.print_exc()
            
        self.stdout.write(self.style.SUCCESS(f"--- Terminé: {total_imported} lignes capteurs importées."))
    
    def clean_ingested_data(self):
        """Applique le nettoyage strict sur les données ingérées."""
        cleaner = SensorDataCleaner(verbose=False)
        
        # Charger toutes les données
        base_cols = [
            'current_intensity', 'temperature_motor', 'vibration_motor',
            'temperature_opposite', 'vibration_opposite', 'opening_flaps'
        ]
        
        qs = SensorData.objects.all().values('id', 'timestamp', *base_cols)
        df = pd.DataFrame(list(qs))
        
        if df.empty:
            return
        
        initial_count = len(df)
        self.stdout.write(f"    📊 Données avant nettoyage: {initial_count:,} lignes")
        
        # Identifier les lignes à supprimer
        to_delete_ids = []
        
        # 1. Lignes avec valeurs manquantes
        missing_mask = df[base_cols].isna().any(axis=1)
        to_delete_ids.extend(df[missing_mask]['id'].tolist())
        
        # 2. Lignes hors seuils
        for sensor, (min_val, max_val) in cleaner.SENSOR_THRESHOLDS.items():
            if sensor in df.columns:
                out_of_range = (df[sensor] < min_val) | (df[sensor] > max_val)
                to_delete_ids.extend(df[out_of_range]['id'].tolist())
        
        # Supprimer les doublons dans la liste
        to_delete_ids = list(set(to_delete_ids))
        
        if to_delete_ids:
            # SQLite limit: delete in batches of 900 to avoid "too many SQL variables" error
            batch_size = 900
            deleted_count = 0
            for i in range(0, len(to_delete_ids), batch_size):
                batch = to_delete_ids[i:i+batch_size]
                deleted_count += SensorData.objects.filter(id__in=batch).delete()[0]
            
            self.stdout.write(self.style.SUCCESS(f"    🧹 Supprimé {deleted_count:,} lignes invalides"))
            
            final_count = SensorData.objects.count()
            retention = (final_count / initial_count * 100) if initial_count > 0 else 0
            self.stdout.write(f"    ✅ Données finales: {final_count:,} lignes (taux de rétention: {retention:.1f}%)")
        else:
            self.stdout.write(self.style.SUCCESS("    ✅ Aucune donnée invalide trouvée"))