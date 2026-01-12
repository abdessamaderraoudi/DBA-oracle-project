import json
import os
import re

class AnomalyDetector:
    def __init__(self):
        # CALCUL DU CHEMIN ABSOLU (INFAILLIBLE)
        # 1. Dossier courant du fichier mod_anomaly.py
        current_dir = os.path.dirname(os.path.abspath(__file__))
        # 2. Remonter vers backend/data
        # On est dans backend/app/modules -> on remonte de 2 crans pour être dans backend/
        backend_dir = os.path.dirname(os.path.dirname(current_dir))
        self.data_path = os.path.join(backend_dir, "data", "synthetic_logs.json")

    def detect(self):
        """Analyse les logs et retourne les alertes"""
        # Vérification stricte
        if not os.path.exists(self.data_path):
            print(f"[ERREUR] Fichier introuvable ici : {self.data_path}")
            return {
                "error": f"Fichier logs introuvable ({self.data_path}).",
                "details": [] # On renvoie une liste vide pour éviter le crash JS
            }

        try:
            with open(self.data_path, 'r') as f:
                logs = json.load(f)
        except Exception as e:
            return {"error": f"JSON malformé : {e}", "details": []}

        anomalies = []
        
        # --- RÈGLES DE DÉTECTION ---
        sql_injection_patterns = [r"OR 1=1", r"--", r"; DROP", r"UNION SELECT"]
        
        for log in logs:
            risk_score = 0
            reasons = []

            # Règle 1 : Injection SQL
            for pattern in sql_injection_patterns:
                if re.search(re.escape(pattern), log['query'], re.IGNORECASE) or "OR 1=1" in log['query']:
                    risk_score += 50
                    reasons.append(f"Pattern Injection SQL détecté")

            # Règle 2 : Commande destructrice
            if "DROP" in log['query'].upper() or "TRUNCATE" in log['query'].upper():
                risk_score += 40
                reasons.append("Commande destructrice (DROP/TRUNCATE)")

            # Règle 3 : Horaire Suspect (La nuit entre 22h et 6h)
            try:
                # Format "2026-01-14 03:00:00"
                hour = int(log['timestamp'].split(' ')[1].split(':')[0])
                if hour < 6 or hour > 22:
                    risk_score += 30
                    reasons.append(f"Accès hors horaires ({hour}h)")
            except:
                pass

            # --- CONCLUSION ---
            if risk_score > 0:
                anomalies.append({
                    "id": log['id'],
                    "user": log['user'],
                    "query": log['query'],
                    "risk_score": risk_score,
                    "level": "CRITIQUE" if risk_score >= 50 else "SUSPECT",
                    "reasons": reasons
                })

        return {
            "total_scanned": len(logs),
            "anomalies_found": len(anomalies),
            "details": anomalies
        }

anomaly_detector = AnomalyDetector()