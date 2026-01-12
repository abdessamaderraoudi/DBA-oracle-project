import os
import oracledb
from dotenv import load_dotenv

load_dotenv()

class OracleConnector:
    def __init__(self):
        self.user = os.getenv("ORACLE_USER", "system")
        self.password = os.getenv("ORACLE_PASSWORD", "oracle")
        self.dsn = os.getenv("ORACLE_DSN", "localhost/XE")
        self.conn = None
        self.mock_mode = False # Par défaut, on veut du VRAI
        
        # Tentative de connexion immédiate
        self.connect()

    def connect(self):
        """Tente une vraie connexion Oracle"""
        try:
            print(f"[INFO] Tentative de connexion à {self.dsn}...")
            self.conn = oracledb.connect(
                user=self.user,
                password=self.password,
                dsn=self.dsn
            )
            print("✅ [SUCCESS] Connecté à Oracle Database (Mode RÉEL)")
            self.mock_mode = False
        except Exception as e:
            print(f"❌ [ERROR] Oracle est injoignable : {e}")
            self.conn = None
            # On laisse mock_mode à False pour bien montrer que c'est "Cassé/Déconnecté"
            # Si vous vouliez que ça bascule en simulation auto, mettez True ici.
            self.mock_mode = False 

    def get_status(self):
        """Retourne l'état pour le Dashboard (Module 1)"""
        if self.conn:
            return {"oracle_status": "Connected", "mode": "Real"}
        else:
            return {"oracle_status": "Disconnected", "mode": "None"}

    def execute_query(self, query, params=None):
        """Exécute une requête SQL"""
        # Si on est déconnecté, on renvoie une erreur ou une liste vide
        if not self.conn and not self.mock_mode:
            print("[WARNING] Requête impossible : Base déconnectée")
            return []

        # Si on est en mode Mock forcé (optionnel)
        if self.mock_mode:
            return self._get_mock_data(query)

        # Mode Réel
        cursor = self.conn.cursor()
        try:
            cursor.execute(query, params or {})
            columns = [col[0] for col in cursor.description]
            rows = cursor.fetchall()
            return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            print(f"Erreur SQL: {e}")
            return []
        finally:
            cursor.close()

    # --- MÉTHODES DE SIMULATION (Pour ne pas faire planter l'API) ---
    def _get_mock_data(self, query):
        if "v$session" in query.lower():
            return [{"SID": 1, "USERNAME": "SYSTEM", "STATUS": "ACTIVE"}]
        return []

    def get_performance_metrics(self):
        """Récupère les requêtes SQL en cours d'exécution"""
        if not self.conn:
            return []

        # Cette requête lie la session active (v$session) au SQL qu'elle exécute (v$sqlarea)
        query = """
        SELECT 
            s.sid, 
            s.serial#, 
            s.username, 
            s.program, 
            q.sql_text, 
            q.cpu_time
        FROM v$session s
        JOIN v$sqlarea q ON s.sql_id = q.sql_id
        WHERE s.type != 'BACKGROUND' 
          AND s.status = 'ACTIVE'
          AND s.username IS NOT NULL
        ORDER BY q.cpu_time DESC
        FETCH FIRST 10 ROWS ONLY
        """
        
        return self.execute_query(query)

    def get_audit_logs(self):
        if not self.conn: return []
        return []

# Instance globale
db = OracleConnector()