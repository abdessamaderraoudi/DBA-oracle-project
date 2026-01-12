import os
import yaml
from openai import OpenAI

class LLMEngine:
    def __init__(self):
        self.prompts = self._load_prompts()
        
        # CONFIGURATION OLLAMA (LOCALE)
        # On pointe vers le port par défaut d'Ollama (11434)
        self.client = OpenAI(
            base_url="http://localhost:11434/v1",
            api_key="ollama" # Clé bidon requise par la librairie, mais ignorée par Ollama
        )
        # Le nom du modèle que vous avez téléchargé (mistral, llama3, tinyllama...)
        self.model_name = "mistral" 

    def _load_prompts(self):
        """Charge le fichier YAML de configuration"""
        try:
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
            path = os.path.join(base_dir, "prompts.yaml")
            with open(path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)
        except Exception as e:
            print(f"Erreur chargement prompts: {e}")
            return {"system_prompt": "Tu es un assistant DBA Oracle expert. {question}"}

    def generate_response(self, question, context="", db_data=""):
        """Génère la réponse via Ollama"""
        
        # 1. Préparation du Prompt
        system_instruction = self.prompts.get("system_prompt", "")
        # On injecte le contexte RAG dans les instructions système
        system_content = system_instruction.format(
            context=context,
            db_data=db_data,
            question=question
        )

        print(f"[IA] Envoi de la question à Ollama ({self.model_name})...")

        try:
            # 2. Appel à l'IA Locale
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_content},
                    {"role": "user", "content": question}
                ],
                temperature=0.3 # Faible créativité pour rester factuel/technique
            )
            return response.choices[0].message.content

        except Exception as e:
            print(f"[ERREUR] Ollama ne répond pas : {e}")
            return "Erreur : Assurez-vous que l'application Ollama tourne sur votre PC."

llm_engine = LLMEngine()