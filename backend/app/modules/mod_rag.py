import os
import chromadb
from chromadb.utils import embedding_functions

# --- CALCUL DU CHEMIN ABSOLU (INFAILLIBLE) ---
# 1. On trouve où est ce fichier (backend/app/modules/mod_rag.py)
current_file_path = os.path.abspath(__file__)
# 2. On remonte de 3 dossiers pour trouver la racine du projet
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current_file_path))))
# 3. On définit le dossier de la base de données
CHROMA_PATH = os.path.join(project_root, "chroma_db")

print(f"--- [DEBUG] Chemin de la DB Vectorielle : {CHROMA_PATH} ---")
# ---------------------------------------------

class RAGEngine:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=CHROMA_PATH)
        self.embedding_fn = embedding_functions.DefaultEmbeddingFunction()
        self.collection = self.client.get_or_create_collection(
            name="oracle_docs",
            embedding_function=self.embedding_fn
        )

    def ingest_data(self, file_path):
        if not os.path.exists(file_path):
            return f"Erreur: Fichier {file_path} introuvable."
            
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        chunks = [p for p in text.split('\n\n') if p.strip()]
        
        if not chunks:
            return "Le fichier est vide ou mal formaté."

        ids = [f"doc_{i}" for i in range(len(chunks))]
        
        # On nettoie avant d'ajouter pour éviter les doublons lors des tests
        try:
            existing_ids = self.collection.get()['ids']
            if existing_ids:
                self.collection.delete(ids=existing_ids)
        except:
            pass

        self.collection.add(
            documents=chunks,
            ids=ids,
            metadatas=[{"source": "oracle_knowledge.txt"}] * len(chunks)
        )
        return f"Succès: {len(chunks)} documents insérés à {CHROMA_PATH}"

    def search(self, query, n_results=2):
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results
        )
        return results['documents'][0] if results['documents'] else []

rag_engine = RAGEngine()