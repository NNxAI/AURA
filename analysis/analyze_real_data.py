"""
Script d'analyse des données réelles AURA
- Analyse des types de pannes dans Suivi_des_arrets.xlsx
- Analyse des colonnes et données dans Dataframemin.7z
"""

import pandas as pd
import os
import sys
from datetime import datetime

def analyze_failures_file(filepath):
    """Analyse le fichier Excel des pannes."""
    print("="*80)
    print("📋 ANALYSE DU FICHIER DES PANNES")
    print("="*80)
    print(f"Fichier: {filepath}\n")
    
    if not os.path.exists(filepath):
        print(f"❌ Fichier introuvable: {filepath}")
        return
    
    try:
        # Lecture du fichier Excel
        df = pd.read_excel(filepath)
        
        print(f"📊 Statistiques générales:")
        print(f"   - Nombre total de lignes: {len(df):,}")
        print(f"   - Nombre de colonnes: {len(df.columns)}")
        print()
        
        print("📝 Colonnes disponibles:")
        for i, col in enumerate(df.columns, 1):
            print(f"   {i}. {col}")
        print()
        
        print("🔍 Aperçu des premières lignes:")
        print(df.head(10).to_string())
        print()
        
        # Analyse des types d'arrêt si la colonne existe
        type_columns = [col for col in df.columns if 'type' in col.lower() or 'arret' in col.lower()]
        
        if type_columns:
            for col in type_columns:
                print(f"\n📊 Analyse de la colonne: '{col}'")
                print("-"*60)
                
                # Compter les valeurs
                value_counts = df[col].value_counts(dropna=False)
                print(f"\n🔢 Distribution des types ({len(value_counts)} types différents):")
                print()
                
                for value, count in value_counts.items():
                    percentage = (count / len(df)) * 100
                    print(f"   {str(value):30s} : {count:5d} occurrences ({percentage:5.1f}%)")
                
                print(f"\n📈 Statistiques:")
                print(f"   - Valeurs uniques: {df[col].nunique()}")
                print(f"   - Valeurs manquantes: {df[col].isna().sum()} ({df[col].isna().sum()/len(df)*100:.1f}%)")
        
        # Analyse des colonnes de date
        date_columns = [col for col in df.columns if 'date' in col.lower() or 'heure' in col.lower()]
        if date_columns:
            print(f"\n📅 Colonnes temporelles:")
            for col in date_columns:
                print(f"   - {col}")
                if not df[col].isna().all():
                    try:
                        dates = pd.to_datetime(df[col], errors='coerce')
                        valid_dates = dates.dropna()
                        if len(valid_dates) > 0:
                            print(f"     • Période: {valid_dates.min()} → {valid_dates.max()}")
                            print(f"     • Valeurs valides: {len(valid_dates)}/{len(df)}")
                    except:
                        print(f"     • Type: {df[col].dtype}")
        
        # Sauvegarde détaillée
        output_file = "pannes_analysis_details.txt"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("="*80 + "\n")
            f.write("ANALYSE DÉTAILLÉE DES PANNES\n")
            f.write("="*80 + "\n\n")
            f.write(f"Fichier: {filepath}\n")
            f.write(f"Date d'analyse: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Nombre total de lignes: {len(df):,}\n\n")
            
            f.write("COLONNES:\n")
            for i, col in enumerate(df.columns, 1):
                f.write(f"{i}. {col}\n")
            
            f.write("\n" + "="*80 + "\n")
            f.write("DONNÉES COMPLÈTES\n")
            f.write("="*80 + "\n\n")
            f.write(df.to_string())
        
        print(f"\n💾 Détails complets sauvegardés dans: {output_file}")
        
    except Exception as e:
        print(f"❌ Erreur lors de l'analyse: {e}")
        import traceback
        traceback.print_exc()


def analyze_sensor_archive(filepath):
    """Analyse l'archive 7z des données capteurs."""
    print("\n" + "="*80)
    print("📊 ANALYSE DE L'ARCHIVE DES CAPTEURS")
    print("="*80)
    print(f"Fichier: {filepath}\n")
    
    if not os.path.exists(filepath):
        print(f"❌ Fichier introuvable: {filepath}")
        return
    
    print("⚠️  Fichier .7z détecté - Extraction nécessaire")
    print()
    
    # Chercher si le CSV existe déjà
    csv_path = filepath.replace('.7z', '.csv')
    
    if os.path.exists(csv_path):
        print(f"✅ Fichier CSV trouvé: {csv_path}")
        analyze_sensor_csv(csv_path)
    else:
        print(f"📦 Le fichier doit être extrait d'abord")
        print(f"💡 Commandes pour extraire:")
        print(f"   - Windows: 7z x \"{filepath}\"")
        print(f"   - PowerShell: Expand-Archive ou 7-Zip")
        print()
        print("⏭️  Si le CSV existe ailleurs, veuillez spécifier le chemin")


def analyze_sensor_csv(filepath):
    """Analyse le fichier CSV des capteurs."""
    print("\n" + "="*80)
    print("📈 ANALYSE DES DONNÉES CAPTEURS")
    print("="*80)
    print(f"Fichier: {filepath}\n")
    
    if not os.path.exists(filepath):
        print(f"❌ Fichier introuvable: {filepath}")
        return
    
    try:
        # Lecture des premières lignes pour avoir une idée
        print("📖 Lecture des premières lignes...")
        df_sample = pd.read_csv(filepath, nrows=1000, on_bad_lines='skip')
        
        print(f"\n📊 Statistiques générales (échantillon de 1000 lignes):")
        print(f"   - Nombre de colonnes: {len(df_sample.columns)}")
        print()
        
        print("📝 Colonnes disponibles:")
        for i, col in enumerate(df_sample.columns, 1):
            print(f"   {i}. {col}")
        print()
        
        print("🔍 Types de données:")
        print(df_sample.dtypes.to_string())
        print()
        
        print("📊 Statistiques descriptives:")
        print(df_sample.describe().to_string())
        print()
        
        print("🔍 Aperçu des premières lignes:")
        print(df_sample.head(10).to_string())
        print()
        
        # Vérifier les valeurs manquantes
        print("❓ Valeurs manquantes:")
        missing = df_sample.isna().sum()
        for col, count in missing.items():
            if count > 0:
                percentage = (count / len(df_sample)) * 100
                print(f"   {col}: {count} ({percentage:.1f}%)")
        
        # Compter le nombre total de lignes (peut prendre du temps)
        print("\n⏳ Comptage du nombre total de lignes...")
        total_lines = sum(1 for _ in open(filepath, 'r', encoding='utf-8', errors='ignore')) - 1  # -1 pour header
        print(f"   📊 Nombre total de lignes: {total_lines:,}")
        
        # Sauvegarde
        output_file = "capteurs_analysis_details.txt"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("="*80 + "\n")
            f.write("ANALYSE DES DONNÉES CAPTEURS\n")
            f.write("="*80 + "\n\n")
            f.write(f"Fichier: {filepath}\n")
            f.write(f"Date d'analyse: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Nombre total de lignes: {total_lines:,}\n\n")
            
            f.write("COLONNES:\n")
            for i, col in enumerate(df_sample.columns, 1):
                f.write(f"{i}. {col}\n")
            
            f.write("\n" + "="*80 + "\n")
            f.write("ÉCHANTILLON DES DONNÉES\n")
            f.write("="*80 + "\n\n")
            f.write(df_sample.head(100).to_string())
        
        print(f"\n💾 Détails complets sauvegardés dans: {output_file}")
        
    except Exception as e:
        print(f"❌ Erreur lors de l'analyse: {e}")
        import traceback
        traceback.print_exc()


def main():
    """Fonction principale."""
    print("="*80)
    print("🔍 ANALYSE DES DONNÉES RÉELLES AURA")
    print("="*80)
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Chemins des fichiers
    base_dir = r"c:\Users\L13\Desktop\AURA\backend_maintenance"
    failures_file = os.path.join(base_dir, "Suivi_des_arrets.xlsx")
    sensor_archive = os.path.join(base_dir, "OCP Docs", "Dataframemin.7z")
    
    # Analyse des pannes
    analyze_failures_file(failures_file)
    
    # Analyse des capteurs
    analyze_sensor_archive(sensor_archive)
    
    # Chercher aussi les fichiers CSV
    print("\n" + "="*80)
    print("🔍 RECHERCHE DE FICHIERS CSV")
    print("="*80)
    
    for root, dirs, files in os.walk(base_dir):
        for file in files:
            if file.lower().endswith('.csv') and 'dataframe' in file.lower():
                csv_path = os.path.join(root, file)
                print(f"\n✅ CSV trouvé: {csv_path}")
                analyze_sensor_csv(csv_path)
    
    print("\n" + "="*80)
    print("✅ ANALYSE TERMINÉE")
    print("="*80)
    print()
    print("📁 Fichiers générés:")
    if os.path.exists("pannes_analysis_details.txt"):
        print("   ✅ pannes_analysis_details.txt")
    if os.path.exists("capteurs_analysis_details.txt"):
        print("   ✅ capteurs_analysis_details.txt")


if __name__ == "__main__":
    main()
