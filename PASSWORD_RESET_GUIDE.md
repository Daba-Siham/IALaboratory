# Guide de réinitialisation de mot de passe - IALaboratory

## 🔄 Flux de réinitialisation de mot de passe

### 1. **Demande de réinitialisation** (`/forgot-password`)
- L'utilisateur entre son email
- Le backend génère un code à 6 chiffres et un token
- Un email est envoyé avec le code (si le compte existe)
- **Route backend**: `POST /api/auth/forgot`

### 2. **Vérification du code** (`/verify-code`)
- L'utilisateur entre le code à 6 chiffres reçu par email
- Le code est validé côté frontend (simulation pour l'UX)
- **Route backend**: Pas de vérification séparée (faite lors du reset)

### 3. **Réinitialisation du mot de passe** (`/reset-password`)
- L'utilisateur entre son nouveau mot de passe
- Le backend vérifie le code et met à jour le mot de passe
- **Route backend**: `POST /api/auth/reset`

## 📧 Configuration email

### Variables d'environnement requises dans `.env` (Backend)

```env
# Configuration SMTP
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USE_SSL=False
MAIL_USERNAME=votre-email@gmail.com
MAIL_PASSWORD=votre-mot-de-passe-application
MAIL_DEFAULT_SENDER=votre-email@gmail.com
```

### Configuration Gmail

1. **Activez l'authentification à 2 facteurs** sur votre compte Gmail
2. **Générez un mot de passe d'application** :
   - Allez dans Paramètres Google > Sécurité
   - Activez l'authentification à 2 facteurs
   - Générez un mot de passe d'application pour "Mail"
3. **Utilisez le mot de passe d'application** dans `MAIL_PASSWORD`

## 🧪 Test du flux

### Script de test automatique
```bash
.\test-password-reset.ps1
```

### Test manuel
1. **Démarrez les services** :
   ```bash
   .\start-dev.ps1
   ```

2. **Testez le flux complet** :
   - Allez sur `http://localhost:5173/forgot-password`
   - Entrez votre email
   - Vérifiez votre boîte email
   - Entrez le code à 6 chiffres
   - Définissez votre nouveau mot de passe

## 🔧 Dépannage

### Email non reçu
- Vérifiez vos spams
- Vérifiez la configuration SMTP dans `.env`
- Vérifiez les logs du backend pour les erreurs d'envoi

### Code invalide
- Le code expire après 1 heure
- Chaque code ne peut être utilisé qu'une fois
- Vérifiez que vous utilisez le bon code

### Erreur de connexion
- Vérifiez que le backend est démarré
- Vérifiez la configuration CORS
- Vérifiez les logs du navigateur (F12)

## 📝 Logs utiles

### Backend (Flask)
```bash
cd IALaboratory-Server
python run.py
```
Les logs d'envoi d'email apparaîtront dans la console.

### Frontend (React)
Ouvrez les outils de développement (F12) pour voir les requêtes API.

## 🚀 Déploiement

### Production
1. **Changez les clés secrètes** dans `.env`
2. **Configurez un vrai serveur SMTP** (SendGrid, Mailgun, etc.)
3. **Activez HTTPS** pour la sécurité
4. **Configurez les domaines CORS** correctement

### Variables d'environnement de production
```env
FLASK_CONFIG=production
SECRET_KEY=clé-secrète-forte
JWT_SECRET_KEY=clé-jwt-forte
MAIL_SERVER=smtp.sendgrid.net
MAIL_PORT=587
MAIL_USERNAME=apikey
MAIL_PASSWORD=votre-clé-sendgrid
CORS_ORIGINS=https://votre-domaine.com
```

