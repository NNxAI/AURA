"""
Script d'analyse des données réelles AURA (version simple sans pandas)
- Analyse des types de pannes dans Suivi_des_arrets.xlsx
"""

import os
from datetime import datetime
from collections import Counter

def analyze_failures_with_openpyxl(filepath):
    """Analyse le fichier Excel des pannes avec openpyxl."""
    print("="*80)
    print("📋 ANALYSE DU FICHIER DES PANNES")
    print("="*80)
    print(f"Fichier: {filepath}\n")
    
    if not os.path.exists(filepath):
        print(f"❌ Fichier introuvable: {filepath}")
        return
    
    try:
        from openpyxl import load_workbook
    except ImportError:
        print("❌ Module openpyxl non installé")
        print("💡 Installation: pip install openpyxl")
        return
    
    try:
        # Chargement du fichier
        print("📖 Chargement du fichier Excel...")
        wb = load_workbook(filepath, data_only=True)
        ws = wb.active
        
        print(f"✅ Fichier chargé: {wb.sheetnames[0]}")
        print()
        
        # Récupération des données
        data = []
        headers = []
        
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if i == 0:
                headers = [str(cell) if cell is not None else f"Col{j}" for j, cell in enumerate(row)]
                print("📝 Colonnes disponibles:")
                for idx, header in enumerate(headers, 1):
                    print(f"   {idx}. {header}")
                print()
            else:
                data.append(row)
        
        total_rows = len(data)
        print(f"📊 Nombre total de lignes de données: {total_rows:,}")
        print()
        
        # Affichage des premières lignes
        print("🔍 Aperçu des 10 premières lignes:")
        print("-"*80)
        for i, row in enumerate(data[:10], 1):
            print(f"\nLigne {i}:")
            for header, value in zip(headers, row):
                print(f"   {header}: {value}")
        print()
        
        # Analyse des colonnes de type d'arrêt
        type_col_indices = []
        for idx, header in enumerate(headers):
            if 'type' in str(header).lower() or 'arret' in str(header).lower():
                type_col_indices.append(idx)
        
        if type_col_indices:
            for col_idx in type_col_indices:
                col_name = headers[col_idx]
                print(f"\n📊 Analyse de la colonne: '{col_name}'")
                print("="*80)
                
                # Compter les types
                types = [row[col_idx] for row in data if row[col_idx] is not None]
                type_counts = Counter(types)
                
                print(f"\n🔢 Distribution des types ({len(type_counts)} types différents):")
                print()
                
                # Trier par fréquence
                for failure_type, count in type_counts.most_common():
                    percentage = (count / total_rows) * 100
                    print(f"   {str(failure_type):30s} : {count:5d} occurrences ({percentage:5.1f}%)")
                
                print(f"\n📈 Statistiques:")
                print(f"   - Total de lignes: {total_rows}")
                print(f"   - Valeurs non vides: {len(types)}")
                print(f"   - Valeurs vides/NULL: {total_rows - len(types)}")
                print(f"   - Types uniques: {len(type_counts)}")
        
        # Analyse des colonnes de date
        print(f"\n📅 Analyse des colonnes temporelles:")
        print("-"*80)
        for idx, header in enumerate(headers):
            if 'date' in str(header).lower() or 'heure' in str(header).lower():
                print(f"\n   Colonne: {header}")
                values = [row[idx] for row in data if row[idx] is not None]
                print(f"   - Valeurs non vides: {len(values)}/{total_rows}")
                if values:
                    print(f"   - Première valeur: {values[0]}")
                    print(f"   - Dernière valeur: {values[-1]}")
        
        # Sauvegarde détaillée
        output_file = "pannes_analysis_complete.txt"
        print(f"\n💾 Sauvegarde des détails dans: {output_file}")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("="*80 + "\n")
            f.write("ANALYSE COMPLÈTE DES PANNES - DONNÉES RÉELLES AURA\n")
            f.write("="*80 + "\n\n")
            f.write(f"Fichier: {filepath}\n")
            f.write(f"Date d'analyse: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Nombre total de lignes: {total_rows:,}\n\n")
            
            f.write("COLONNES:\n")
            f.write("-"*80 + "\n")
            for i, header in enumerate(headers, 1):
                f.write(f"{i}. {header}\n")
            
            # Distribution des types
            if type_col_indices:
                for col_idx in type_col_indices:
                    col_name = headers[col_idx]
                    f.write(f"\n{'='*80}\n")
                    f.write(f"DISTRIBUTION DES TYPES - Colonne: {col_name}\n")
                    f.write(f"{'='*80}\n\n")
                    
                    types = [row[col_idx] for row in data if row[col_idx] is not None]
                    type_counts = Counter(types)
                    
                    for failure_type, count in type_counts.most_common():
                        percentage = (count / total_rows) * 100
                        f.write(f"{str(failure_type):30s} : {count:5d} ({percentage:5.1f}%)\n")
            
            # Toutes les données
            f.write(f"\n{'='*80}\n")
            f.write("TOUTES LES DONNÉES\n")
            f.write(f"{'='*80}\n\n")
            
            f.write("LIGNE | " + " | ".join(headers) + "\n")
            f.write("-"*80 + "\n")
            
            for i, row in enumerate(data, 1):
                f.write(f"{i:4d}  | " + " | ".join(str(cell) if cell is not None else "" for cell in row) + "\n")
        
        print(f"✅ Analyse complète sauvegardée!")
        
        # Résumé pour le nettoyage
        if type_col_indices:
            col_idx = type_col_indices[0]
            types = [row[col_idx] for row in data if row[col_idx] is not None]
            type_counts = Counter(types)
            
            print(f"\n{'='*80}")
            print("📋 RÉSUMÉ POUR LE PIPELINE DE NETTOYAGE")
            print("="*80)
            print(f"\n🔢 Types de pannes trouvés: {len(type_counts)}")
            print("\nListe complète:")
            for failure_type in sorted(type_counts.keys()):
                print(f"   - {failure_type}")
        
        wb.close()
        
    except Exception as e:
        print(f"❌ Erreur lors de l'analyse: {e}")
        import traceback
        traceback.print_exc()


def analyze_csv_simple(filepath):
    """Analyse simple d'un fichier CSV sans pandas."""
    print("\n" + "="*80)
    print("📈 ANALYSE DES DONNÉES CAPTEURS (CSV)")
    print("="*80)
    print(f"Fichier: {filepath}\n")
    
    if not os.path.exists(filepath):
        print(f"❌ Fichier introuvable: {filepath}")
        return
    
    try:
        print("📖 Lecture des premières lignes...")
        
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            # Lire l'en-tête
            header = f.readline().strip()
            columns = header.split(',')
            
            print(f"\n📊 Nombre de colonnes: {len(columns)}")
            print("\n📝 Colonnes disponibles:")
            for i, col in enumerate(columns, 1):
                print(f"   {i}. {col.strip('\"')}")
            
            # Lire quelques lignes
            print("\n🔍 Aperçu des 10 premières lignes:")
            print("-"*80)
            for i in range(10):
                line = f.readline().strip()
                if not line:
                    break
                print(f"Ligne {i+1}: {line[:200]}...")  # Premiers 200 caractères
        
        # Compter les lignes
        print("\n⏳ Comptage du nombre total de lignes...")
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            total_lines = sum(1 for _ in f) - 1  # -1 pour header
        
        print(f"   📊 Nombre total de lignes: {total_lines:,}")
        
        # Sauvegarde
        output_file = "capteurs_analysis_simple.txt"
        with open(output_file, 'w', encoding='utf-8') as out:
            out.write("="*80 + "\n")
            out.write("ANALYSE DES DONNÉES CAPTEURS\n")
            out.write("="*80 + "\n\n")
            out.write(f"Fichier: {filepath}\n")
            out.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            out.write(f"Total lignes: {total_lines:,}\n\n")
            
            out.write("COLONNES:\n")
            for i, col in enumerate(columns, 1):
                out.write(f"{i}. {col.strip('\"')}\n")
        
        print(f"\n💾 Analyse sauvegardée dans: {output_file}")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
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
    
    # Analyse des pannes
    analyze_failures_with_openpyxl(failures_file)
    
    # Chercher les fichiers CSV
    print("\n" + "="*80)
    print("🔍 RECHERCHE DE FICHIERS CSV")
    print("="*80)
    
    csv_files = []
    for root, dirs, files in os.walk(base_dir):
        for file in files:
            if file.lower().endswith('.csv'):
                csv_path = os.path.join(root, file)
                print(f"\n✅ CSV trouvé: {csv_path}")
                csv_files.append(csv_path)
                analyze_csv_simple(csv_path)
    
    if not csv_files:
        print("\n⚠️  Aucun fichier CSV trouvé")
        print("💡 Si les données sont dans un .7z, il faut d'abord extraire l'archive")
    
    print("\n" + "="*80)
    print("✅ ANALYSE TERMINÉE")
    print("="*80)
    print()
    print("📁 Fichiers générés:")
    if os.path.exists("pannes_analysis_complete.txt"):
        print("   ✅ pannes_analysis_complete.txt")
    if os.path.exists("capteurs_analysis_simple.txt"):
        print("   ✅ capteurs_analysis_simple.txt")


if __name__ == "__main__":
    main()
