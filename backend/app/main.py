from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# --- IMPORTS DES MODULES ---
from app.core.database import db
from app.modules.mod_rag import rag_engine
from app.modules.mod_llm import llm_engine
from app.modules.mod_security import security_auditor
from app.modules.mod_anomaly import anomaly_detector
from app.modules.mod_backup import backup_manager

app = FastAPI(title="Projet DBA 2026 API")

class QueryRequest(BaseModel):
    question: str

class RecoveryRequest(BaseModel):
    scenario: str

# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "online", "project": "Plateforme DBA Oracle AI"}

# --- MODULE 1 : MONITORING ORACLE ---

@app.get("/api/oracle/status")
def get_oracle_status():
    # Utilise la méthode get_status qu'on a définie dans database.py
    return db.get_status()

# 👇 --- AJOUTEZ CES DEUX ROUTES QUI MANQUAIENT --- 👇
@app.get("/api/oracle/audit")
def get_audit():
    return db.get_audit_logs()

@app.get("/api/oracle/performance")
def get_performance():
    return db.get_performance_metrics()
# 👆 ----------------------------------------------- 👆


# --- MODULE 2 & 3 : IA & RAG ---

@app.post("/api/ai/rag-search")
def search_knowledge_base(request: QueryRequest):
    results = rag_engine.search(request.question)
    return {"results": results}

@app.post("/api/ai/chat")
def chat_with_dba(request: QueryRequest):
    context_list = rag_engine.search(request.question)
    context_text = "\n".join(context_list) if context_list else "Pas de documentation trouvée."

    response = llm_engine.generate_response(
        question=request.question,
        context=context_text,
        db_data="Données temps réel disponibles dans le dashboard."
    )

    return {
        "response": response,
        "context_used": context_list
    }

# --- MODULE 4 & 6 : SÉCURITÉ ---

@app.post("/api/security/scan")
def run_security_audit():
    return security_auditor.run_full_audit()

@app.post("/api/security/anomalies")
def check_anomalies():
    return anomaly_detector.detect()

# --- MODULE 7 & 8 : BACKUP & RECOVERY ---

@app.get("/api/backup/analyze")
def get_backup_strategy():
    return backup_manager.analyze_strategy()

@app.post("/api/recovery/generate")
def generate_recovery(req: RecoveryRequest):
    return backup_manager.generate_recovery_plan(req.scenario)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)