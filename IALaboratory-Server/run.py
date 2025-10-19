# run.py — lanceur simple
import os
from dotenv import load_dotenv

# Charger les variables d'env AVANT la création de l'app
load_dotenv()

from app import create_app  # pas d'import de Config ici

app = create_app()

if __name__ == "__main__":
    host = os.getenv("FLASK_RUN_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_RUN_PORT", os.getenv("PORT", "5000")))
    debug = (os.getenv("FLASK_DEBUG") or "0").lower() in ("1", "true", "yes", "on")
    app.run(host=host, port=port, debug=debug)
