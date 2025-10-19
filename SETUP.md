# Configuration IALaboratory - Backend Flask + Frontend React

## 🚀 Démarrage rapide

### 1. Configuration de la base de données PostgreSQL

```sql
-- Créer la base de données
CREATE DATABASE ialaboratory_db;

-- Créer un utilisateur (optionnel)
CREATE USER ialab_user WITH PASSWORD 'password';
GRANT ALL PRIVILEGES ON DATABASE ialaboratory_db TO ialab_user;
```

### 2. Configuration des variables d'environnement

#### Backend (IALaboratory-Server)
Créez un fichier `.env` dans le dossier `IALaboratory-Server/` :

```env
# Configuration de l'environnement de développement
FLASK_CONFIG=development
FLASK_ENV=development
FLASK_DEBUG=1
FLASK_RUN_HOST=127.0.0.1
FLASK_RUN_PORT=5000

# Base de données PostgreSQL
DATABASE_URL=postgresql://postgres:password@localhost:5432/ialaboratory_db

# Clés de sécurité (à changer en production)
SECRET_KEY=your-secret-key-change-in-production
JWT_SECRET_KEY=your-jwt-secret-key-change-in-production

# CORS - autoriser le frontend React
CORS_ORIGINS=http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173

# Configuration API
API_PREFIX=/api
```

#### Frontend (IALaboratory-Client)
Créez un fichier `.env` dans le dossier `IALaboratory-Client/` :

```env
# URL de l'API backend
VITE_API_URL=http://localhost:5000/api
```

### 3. Installation des dépendances

#### Backend
```bash
cd IALaboratory-Server
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
```

#### Frontend
```bash
cd IALaboratory-Client
npm install
```

### 4. Initialisation de la base de données

```bash
cd IALaboratory-Server
flask db upgrade
```

### 5. Démarrage des services

#### Option 1: Script automatique
```bash
.\start-dev.ps1
```

#### Option 2: Manuel
```bash
# Terminal 1 - Backend
cd IALaboratory-Server
python run.py

# Terminal 2 - Frontend
cd IALaboratory-Client
npm run dev
```

## 🔧 Configuration CORS

La configuration CORS est maintenant correctement configurée pour permettre la communication entre :
- Frontend React : `http://localhost:5173`
- Backend Flask : `http://localhost:5000`

## 📡 Endpoints API disponibles

- **Health Check**: `GET /api/health`
- **Authentification**: 
  - `POST /api/auth/register`
  - `POST /api/auth/login`
  - `GET /api/auth/me`
- **Datasets**: `/api/datasets/*`
- **Training**: `/api/training/*`
- **Admin**: `/api/admin/*`

## 🐛 Dépannage

### Erreur CORS
Si vous rencontrez des erreurs CORS, vérifiez que :
1. Le fichier `.env` du backend contient les bonnes origines CORS
2. Le frontend utilise la bonne URL API
3. Les deux services sont démarrés

### Erreur de base de données
1. Vérifiez que PostgreSQL est démarré
2. Vérifiez la chaîne de connexion dans `.env`
3. Exécutez `flask db upgrade` pour créer les tables

### Erreur de port
Si les ports 5000 ou 5173 sont occupés, modifiez les variables d'environnement correspondantes.

