# Guide de démarrage pour le projet IALABORATORY

Ce projet contient deux parties principales :
- **IALaboratory-Server** (backend Python/Flask)
- **IALaboratory-Client** (frontend React)

Voici les étapes pour installer, configurer et lancer le projet sur une nouvelle machine.

---

## 1. Prérequis
- Python 3.10+ (recommandé)
- Node.js (version 18+ recommandée)
- Git (pour cloner le projet)
- (Optionnel) Docker si vous souhaitez utiliser les conteneurs

---

## 2. Cloner le projet
```bash
git clone <url-du-repo>
cd generateur-automatique/IALaboratory
```

---

## 3. Installation du backend (IALaboratory-Server)

```bash
cd IALaboratory-Server
python -m venv .venv
.venv\Scripts\activate  # (Windows)
# ou
source .venv/bin/activate  # (Linux/Mac)

pip install -r requirements.txt
```

Configurer les variables d'environnement si besoin (voir `.env` ou `.env.production`).

Initialiser la base de données si nécessaire :
```bash
# Exemple avec un script fourni
python scripts/seed_admin.py
python scripts/seed_models.py
```

Pour lancer le serveur :
```bash
python run.py
```

---

## 4. Installation du frontend (IALaboratory-Client)

```bash
cd ../IALaboratory-Client
npm install
```

Pour lancer le serveur de développement :
```bash
npm run dev
```

L'application sera accessible sur [http://localhost:5173](http://localhost:5173)

---

## 5. Utilisation
- Accédez à l'interface web via le frontend.
- Les API sont servies par le backend sur le port 5000 (par défaut).
- Pour toute modification du code, relancez le serveur concerné.

---

## 6. Conseils pour les contributeurs
- Créez une branche pour chaque nouvelle fonctionnalité ou correction.
- Faites des commits clairs et réguliers.
- Documentez vos changements.
- Utilisez les scripts de test pour valider vos modifications.

---

## 7. Dépannage
- Si un package manque, installez-le avec `pip install <package>` ou `npm install <package>`.
- Vérifiez que la bonne version de Python/Node est utilisée.
- Consultez les logs du terminal pour toute erreur.

---

## 8. Contact
Pour toute question, contactez le responsable du projet ou ouvrez une issue sur le dépôt Git.
