# scripts/seed_admin.py
from datetime import datetime, timezone
import os, sys
from pathlib import Path
from werkzeug.security import generate_password_hash
from dotenv import load_dotenv

# -- S'assurer que le dossier racine est dans sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

load_dotenv()

# ajoute la racine projet au PYTHONPATH
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from app import create_app
from app.extensions import db
from app.models.user import User  # adapte si le nom est différent


def main():
    app = create_app()
    with app.app_context():
        email = os.getenv("ADMIN_EMAIL", "admin@example.com")
        pwd = os.getenv("ADMIN_PASSWORD", "admin123")
        full_name = ("Admin", "User")

        exists = db.session.query(User).filter_by(email=email).first()
        if exists:
            print(f"Admin déjà présent: {email}")
            return

        u = User(
            nom=full_name[0],
            prenom=full_name[1],
            email=email,
            password=generate_password_hash(pwd),
            role="admin",
            created_at=datetime.now(timezone.utc),
        )
        db.session.add(u)
        db.session.commit()
        print(f"✅ Admin créé: {email} / {pwd}")

if __name__ == "__main__":
    main()