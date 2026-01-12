import sys
import os

# --- FIX DES IMPORTS ---
# On récupère le chemin du dossier actuel (modules)
current_dir = os.path.dirname(os.path.abspath(__file__))
# On récupère le dossier parent (app)
parent_dir = os.path.dirname(current_dir)
# On ajoute le dossier parent à la liste de recherche de Python
sys.path.append(parent_dir)

# Maintenant, Python peut trouver "database" directement
try:
    from app.core.database import db
except ImportError:
    # Plan B : Si on lance depuis la racine du projet
    from app.database import db

# --- FIN DU FIX ---


class BackupManager:
    def __init__(self):
        # Plus de données en dur ici. Tout est dynamique.
        pass

    def _get_real_db_stats(self):
        """
        Méthode privée qui interroge la VRAIE base de données.
        """
        stats = {
            "size_gb": 0,
            "archive_log_mode": False,
            "status": "UNKNOWN", # ARCHIVELOG ou NOARCHIVELOG
            "connected": False
        }

        if not db.conn:
            print("⚠️ [BACKUP] Pas de connexion Oracle active.")
            return stats

        try:
            stats["connected"] = True
            
            # 1. Récupération de la taille (Somme des fichiers de données)
            query_size = "SELECT ROUND(SUM(bytes)/1024/1024/1024, 2) as GB FROM dba_data_files"
            res_size = db.execute_query(query_size)
            if res_size and res_size[0].get('GB'):
                stats["size_gb"] = float(res_size[0]['GB'])
            
            # 2. Récupération du mode (Archivelog ?)
            query_mode = "SELECT log_mode FROM v$database"
            res_mode = db.execute_query(query_mode)
            if res_mode and res_mode[0].get('LOG_MODE'):
                mode = res_mode[0]['LOG_MODE']
                stats["status"] = mode
                stats["archive_log_mode"] = (mode == "ARCHIVELOG")

            print(f"✅ [BACKUP] Données réelles : {stats['size_gb']} GB | Mode : {stats['status']}")

        except Exception as e:
            print(f"❌ [BACKUP] Erreur SQL : {e}")

        return stats

    def analyze_strategy(self):
        """Module 7: Analyse réelle et recommandation"""
        
        # On va chercher les vraies infos
        real_stats = self._get_real_db_stats()
        
        size = real_stats["size_gb"]
        is_archivelog = real_stats["archive_log_mode"]
        
        recommendation = {
            "status": "INCONNU",
            "current_size": f"{size} GB",
            "strategy": "",
            "commands": []
        }

        # Cas 1 : Pas de connexion ou erreur
        if not real_stats["connected"]:
            recommendation["status"] = "ERREUR"
            recommendation["strategy"] = "Impossible de se connecter à la base pour l'analyse."
            return recommendation

        # Cas 2 : Base en NOARCHIVELOG (Danger critique)
        if not is_archivelog:
            recommendation["status"] = "CRITIQUE"
            recommendation["strategy"] = "⚠️ Votre base est en NOARCHIVELOG ! Les sauvegardes à chaud sont impossibles."
            recommendation["commands"] = [
                "-- ACTION REQUISE : Activer l'Archivelog",
                "SHUTDOWN IMMEDIATE;",
                "STARTUP MOUNT;",
                "ALTER DATABASE ARCHIVELOG;",
                "ALTER DATABASE OPEN;",
                "ARCHIVE LOG LIST;"
            ]
            return recommendation

        # Cas 3 : Base saine -> On propose une stratégie selon la taille
        recommendation["status"] = "OPTIMAL"

        if size < 10:
            # Petite base (< 10GB)
            recommendation["strategy"] = "Stratégie Simple : Full Backup Quotidien (Base légère)"
            recommendation["commands"] = [
                "CONFIGURE CONTROLFILE AUTOBACKUP ON;",
                "BACKUP AS COMPRESSED BACKUPSET DATABASE PLUS ARCHIVELOG DELETE INPUT;"
            ]
        elif size < 500:
            # Base Moyenne (Standard) 
            recommendation["strategy"] = "Stratégie Incrémentale Standard (Level 0 Dimanche, Level 1 Semaine)"
            recommendation["commands"] = [
                "-- Dimanche (Full virtuelle) :",
                "BACKUP INCREMENTAL LEVEL 0 DATABASE PLUS ARCHIVELOG;",
                "",
                "-- Lundi-Samedi (Différentielle) :",
                "BACKUP INCREMENTAL LEVEL 1 DATABASE PLUS ARCHIVELOG;"
            ]
        else:
            # Très grosse base (> 500GB)
            recommendation["strategy"] = "Stratégie Big Data (Incrémentale + Block Change Tracking)"
            recommendation["commands"] = [
                "-- Activer le suivi des blocs pour accélérer les backups :",
                "ALTER DATABASE ENABLE BLOCK CHANGE TRACKING USING FILE '/u01/app/oracle/bct.f';",
                "BACKUP INCREMENTAL LEVEL 1 FOR RECOVER OF COPY WITH TAG 'incr_update' DATABASE;"
            ]

        return recommendation

    def generate_recovery_plan(self, scenario):
        """Module 8: Génère le script de réparation (Template)"""
        plan = {
            "scenario": scenario,
            "steps": [],
            "rman_script": ""
        }

        if scenario == "loss_controlfile":
            plan["steps"] = ["Arrêter l'instance (ABORT)", "Démarrer en NOMOUNT", "Restaurer Controlfile"]
            plan["rman_script"] = "RMAN> STARTUP NOMOUNT;\nRMAN> RESTORE CONTROLFILE FROM AUTOBACKUP;\nRMAN> ALTER DATABASE MOUNT;\nRMAN> RECOVER DATABASE;\nRMAN> ALTER DATABASE OPEN RESETLOGS;"
        
        elif scenario == "loss_datafile":
            plan["steps"] = ["Mettre le datafile offline", "Restaurer le fichier", "Recover", "Online"]
            plan["rman_script"] = "SQL> ALTER DATABASE DATAFILE 4 OFFLINE;\nRMAN> RESTORE DATAFILE 4;\nRMAN> RECOVER DATAFILE 4;\nSQL> ALTER DATABASE DATAFILE 4 ONLINE;"

        elif scenario == "table_drop":
            plan["steps"] = ["Utiliser Flashback Table (si configuré)", "Sinon Point-in-Time Recovery (PITR)"]
            plan["rman_script"] = """
-- Si la corbeille est active :
SQL> FLASHBACK TABLE ma_table TO BEFORE DROP;
-- Sinon RMAN PITR :
RMAN> RUN { 
  SET UNTIL TIME "TO_DATE('2026-01-14 09:00:00', 'YYYY-MM-DD HH24:MI:SS')";
  RESTORE DATABASE; RECOVER DATABASE; 
}"""
            
        return plan

# --- INSTANCE FINALE (C'est ça qui corrigeait ton erreur d'import) ---
backup_manager = BackupManager()