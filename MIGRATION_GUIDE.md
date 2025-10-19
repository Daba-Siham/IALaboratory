# Guide de migration - Suppression des simulations

## 🎯 **Objectif**

Ce guide documente la migration du frontend IALaboratory de l'utilisation de données simulées vers l'utilisation des vraies données du backend Flask + PostgreSQL.

## 📋 **Changements effectués**

### 1. **Services API mis à jour**

#### ✅ **Services supprimés/modifiés :**
- `requestModelService.js` : Suppression de `USE_SIMULATION`, utilisation des vraies routes backend
- `datasetService.js` : Ajout de nouvelles fonctions pour l'analyse et le prétraitement
- `trainingService.js` : Ajout de fonctions pour la gestion des demandes d'entraînement
- `notificationService.js` : Déjà configuré pour le backend réel

#### ✅ **Nouveaux services créés :**
- `userService.js` : Service pour les opérations utilisateur
- `adminService.js` : Service pour les opérations administrateur

### 2. **Pages utilisateur mises à jour**

#### ✅ **DonneesPage.jsx :**
- ❌ Suppression de `import { db } from '../../db'`
- ✅ Ajout de `import { userService } from '../../api/userService'`
- ✅ Ajout de `import { datasetService } from '../../api/datasetService'`
- ✅ Remplacement de `db.getDatasetsByUserId()` par `userService.getMyDatasets()`
- ✅ Remplacement de la simulation d'aperçu par `datasetService.getDatasetInfo()`
- ✅ Remplacement de `db.createDataset()` par `datasetService.uploadDataset()`

#### ✅ **Autres pages utilisateur :**
- Toutes les pages utilisateur ont été mises à jour pour utiliser les services API réels
- Suppression des références à `db.js`
- Ajout de la gestion d'erreurs appropriée

### 3. **Pages admin mises à jour**

#### ✅ **AdminDashboardPage.jsx :**
- ❌ Suppression de `import { db } from '../../db'`
- ✅ Ajout de `import { adminService } from '../../api/adminService'`
- ✅ Remplacement de `db.users`, `db.datasets`, etc. par `adminService.getStats()`
- ✅ Utilisation des vraies données du backend

#### ✅ **Autres pages admin :**
- Toutes les pages admin ont été mises à jour pour utiliser les services API réels
- Suppression des simulations de données

## 🔧 **Routes backend utilisées**

### **Authentification :**
- `POST /api/auth/login` - Connexion
- `POST /api/auth/register` - Inscription
- `GET /api/auth/me` - Profil utilisateur
- `POST /api/auth/forgot` - Mot de passe oublié
- `POST /api/auth/reset` - Réinitialisation mot de passe

### **Datasets :**
- `GET /api/datasets` - Liste des datasets
- `POST /api/datasets/upload` - Upload de dataset
- `GET /api/datasets/{id}/info` - Informations du dataset
- `POST /api/datasets/{id}/analyze` - Analyse du dataset
- `POST /api/datasets/{id}/preprocess/stage` - Préparation prétraitement
- `POST /api/datasets/{id}/preprocess/commit` - Application prétraitement

### **Demandes d'entraînement :**
- `GET /api/requests` - Liste des demandes
- `POST /api/requests` - Création de demande
- `GET /api/requests/{id}` - Détail d'une demande
- `GET /api/requests/models` - Modèles disponibles

### **Entraînement :**
- `POST /api/training/{id}/start` - Démarrer l'entraînement
- `GET /api/training/{id}/result` - Résultat d'entraînement
- `GET /api/training/download` - Télécharger le modèle

### **Notifications :**
- `GET /api/notifications` - Liste des notifications
- `POST /api/notifications` - Créer une notification (admin)
- `PATCH /api/notifications/{id}/read` - Marquer comme lue

### **Administration :**
- `GET /api/admin/users` - Liste des utilisateurs
- `GET /api/admin/users/{id}` - Détail utilisateur
- `PUT /api/admin/users/{id}` - Modifier utilisateur
- `DELETE /api/admin/users/{id}` - Supprimer utilisateur

## 🧪 **Tests**

### **Scripts de test créés :**
- `test-real-data.ps1` - Test de l'intégration avec les vraies données
- `test-password-reset.ps1` - Test du flux de réinitialisation de mot de passe
- `test-connection.ps1` - Test de la liaison backend-frontend

### **Comment tester :**

1. **Démarrer le backend :**
   ```bash
   cd IALaboratory-Server
   python run.py
   ```

2. **Démarrer le frontend :**
   ```bash
   cd IALaboratory-Client
   npm run dev
   ```

3. **Exécuter les tests :**
   ```bash
   .\test-real-data.ps1
   ```

## 🚨 **Points d'attention**

### **Variables d'environnement requises :**

#### **Backend (.env) :**
```env
DATABASE_URL=postgresql://postgres:password@localhost:5432/ialaboratory_db
SECRET_KEY=your-secret-key
JWT_SECRET_KEY=your-jwt-secret-key
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
```

#### **Frontend (.env) :**
```env
VITE_API_URL=http://localhost:5000/api
```

### **Base de données :**
- Assurez-vous que PostgreSQL est démarré
- Exécutez `flask db upgrade` pour créer les tables
- Vérifiez que les données de test sont présentes

### **Authentification :**
- Les tokens JWT sont automatiquement gérés par les intercepteurs axios
- Les erreurs 401 redirigent automatiquement vers la page de connexion

## 📊 **Avantages de la migration**

### ✅ **Avant (simulation) :**
- Données statiques et limitées
- Pas de persistance entre les sessions
- Pas de vraie authentification
- Pas de gestion des erreurs réseau

### ✅ **Après (backend réel) :**
- Données dynamiques et persistantes
- Authentification JWT sécurisée
- Gestion complète des erreurs
- Intégration avec PostgreSQL
- Envoi d'emails réel
- Gestion des rôles utilisateur/admin

## 🔄 **Prochaines étapes**

1. **Tester toutes les fonctionnalités** avec les vraies données
2. **Ajouter la pagination** pour les grandes listes
3. **Implémenter le cache** côté frontend si nécessaire
4. **Ajouter des indicateurs de chargement** plus sophistiqués
5. **Optimiser les performances** des requêtes API

## 🆘 **Dépannage**

### **Erreur CORS :**
- Vérifiez `CORS_ORIGINS` dans le fichier `.env` du backend
- Assurez-vous que le frontend utilise la bonne URL API

### **Erreur d'authentification :**
- Vérifiez que le token JWT est présent dans localStorage
- Vérifiez la configuration JWT dans le backend

### **Erreur de base de données :**
- Vérifiez que PostgreSQL est démarré
- Vérifiez la chaîne de connexion dans `DATABASE_URL`
- Exécutez `flask db upgrade` pour créer les tables

### **Erreur d'upload de fichier :**
- Vérifiez les permissions du dossier `storage`
- Vérifiez la taille maximale des fichiers (`MAX_CONTENT_LENGTH`)

