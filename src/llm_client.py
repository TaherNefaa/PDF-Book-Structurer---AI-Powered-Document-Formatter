import os
import json
from groq import Groq
from pathlib import Path


def load_env_file():
    """Charge les variables du fichier .env"""
    env_path = Path(__file__).parent.parent / ".env"
    
    if not env_path.exists():
        return
    
    with open(env_path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            if '=' in line:
                key, val = line.split('=', 1)
                os.environ[key.strip()] = val.strip()


def call_groq_json(prompt, model="openai/gpt-oss-20b"):
    # Charger .env d'abord
    load_env_file()
    
    api_key = os.environ.get("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY introuvable")

    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[
            {
                "role": "system",
                "content": (
                    "Tu es un extracteur strict de sommaire. "
                    "Tu dois retourner uniquement du JSON valide, sans texte autour."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    content = response.choices[0].message.content.strip()

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        start = content.find("{")
        end = content.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(content[start:end + 1])
        raise ValueError(f"Réponse JSON invalide du modèle : {content}")