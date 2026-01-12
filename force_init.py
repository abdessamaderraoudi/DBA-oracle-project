import os
import sys

# On force l'ajout du dossier courant pour trouver le backend
sys.path.append(os.getcwd())

from backend.app.modules.mod_rag import rag_engine, CHROMA_PATH

print("--- FORÇAGE DE L'INITIALISATION ---")
print(f"Cible de la base de données : {CHROMA_PATH}")

# Chemin vers les données
data_file = os.path.join(os.getcwd(), "backend", "data", "oracle_knowledge.txt")

if not os.path.exists(data_file):
    # Création automatique du fichier de données s'il n'existe pas
    print("Fichier de données absent. Création d'un fichier de test...")
    os.makedirs(os.path.dirname(data_file), exist_ok=True)
    with open(data_file, "w", encoding="utf-8") as f:
        f.write("ORA-01017: invalid username/password.\nCause: Mot de passe faux.\nSolution: Vérifier login.\n\n")
        f.write("Optimisation: Pour une requête lente, vérifier les index.\nUtiliser V$SQLAREA.\n\n")
    print("Fichier de test créé.")

# Injection
print("Injection des données en cours...")
try:
    res = rag_engine.ingest_data(data_file)
    print(res)
except Exception as e:
    print(f"Erreur: {e}")

# Vérification directe
print("\n--- VÉRIFICATION DU CONTENU ---")
count = rag_engine.collection.count()
print(f"Nombre de documents dans la base : {count}")

if count > 0:
    print("TEST DE RECHERCHE :")
    print(rag_engine.search("requête lente"))
    print("\n>>> SUCCÈS TOTAL. Vous pouvez relancer le serveur.")
else:
    print("\n>>> ÉCHEC. La base est vide.")