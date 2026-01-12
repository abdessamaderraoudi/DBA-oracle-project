import sys
# Ajoute le dossier courant au path pour trouver les modules
sys.path.append(".") 

from backend.app.modules.mod_rag import rag_engine

print("--- Démarrage de l'initialisation RAG ---")
file_path = "backend/data/oracle_knowledge.txt"

print(f"Indexation du fichier : {file_path}...")
result = rag_engine.ingest_data(file_path)
print(result)

print("\n--- Test de recherche immédiat ---")
query = "mon utilisateur est bloqué"
print(f"Question : '{query}'")
reponse = rag_engine.search(query)
print(f"Trouvé dans la doc : {reponse}")