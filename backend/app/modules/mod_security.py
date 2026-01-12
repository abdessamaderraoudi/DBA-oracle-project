from app.core.database import db

class SecurityAuditor:
    def __init__(self):
        # On récupère l'instance de la DB connectée
        self.db = db

    def scan_privileged_users(self):
        """Détecte les utilisateurs avec le rôle DBA"""
        query = "SELECT grantee, granted_role FROM dba_role_privs WHERE granted_role = 'DBA'"
        
        if self.db.mock_mode:
            # Simulation de faille si pas de vraie DB
            return [
                {"GRANTEE": "SYSTEM", "GRANTED_ROLE": "DBA"},
                {"GRANTEE": "STAGIAIRE_WEB", "GRANTED_ROLE": "DBA"} 
            ]
        
        try:
            return self.db.execute_query(query)
        except Exception as e:
            print(f"Erreur scan privilèges: {e}")
            return []

    def check_default_passwords(self):
        """Vérifie si des comptes par défaut connus sont ouverts"""
        # On cherche spécifiquement SCOTT, TIGER, etc. avec un statut OPEN
        query = """
        SELECT username, account_status 
        FROM dba_users 
        WHERE username IN ('SCOTT', 'TIGER', 'HR', 'OE', 'SH', 'DEMO', 'TEST') 
        AND account_status = 'OPEN'
        """
        
        try:
            # On utilise self.db (déjà initialisé dans __init__)
            results = self.db.execute_query(query)
            return results
        except Exception as e:
            print(f"Erreur scan passwords: {e}")
            return []

    def run_full_audit(self):
        """Lance tous les scans et génère un rapport"""
        # 1. Exécution des scans
        priv_users = self.scan_privileged_users()
        weak_users = self.check_default_passwords()
        
        # 2. Initialisation du rapport
        report = {
            "score": 100,
            "risks": [],
            "details": {}
        }

        # 3. Analyse des Privilèges DBA
        if isinstance(priv_users, list):
            for user in priv_users:
                # Si l'utilisateur n'est pas SYS ou SYSTEM, c'est une faille
                if user.get('GRANTEE') not in ['SYS', 'SYSTEM']:
                    report['score'] -= 20
                    report['risks'].append(f"CRITIQUE: L'utilisateur '{user.get('GRANTEE')}' a les droits DBA !")
        
        # 4. Analyse des Comptes par défaut (SCOTT, etc.)
        if isinstance(weak_users, list):
            for user in weak_users:
                # Si le compte est OPEN, c'est une faille
                if user.get('ACCOUNT_STATUS') == 'OPEN':
                    report['score'] -= 10
                    report['risks'].append(f"MOYEN: Compte par défaut '{user.get('USERNAME')}' est ACTIF (Danger) !")

        # 5. Compilation finale
        report['details'] = {
            "privileged_users": priv_users, 
            "weak_accounts": weak_users
        }
        
        # Si le score tombe sous 0, on le remet à 0
        if report['score'] < 0: report['score'] = 0
            
        return report

# Instanciation de l'objet pour qu'il soit importable par main.py
security_auditor = SecurityAuditor()