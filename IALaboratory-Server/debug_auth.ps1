# Script de debug pour l'authentification
# Usage: .\debug_auth.ps1

Write-Host "🔍 Debug de l'authentification" -ForegroundColor Green

# 1. Test de connexion simple
Write-Host "`n1. Test de connexion..." -ForegroundColor Yellow
try {
    $loginBody = @{ email = 'admin@example.com'; password = 'admin1234' } | ConvertTo-Json
    Write-Host "Body envoyé: $loginBody" -ForegroundColor Cyan
    
    $login = Invoke-RestMethod `
        -Uri 'http://127.0.0.1:5000/api/auth/login' `
        -Method Post `
        -Body $loginBody `
        -ContentType 'application/json'
    
    Write-Host "✅ Connexion réussie" -ForegroundColor Green
    Write-Host "Réponse complète:" -ForegroundColor Cyan
    $login | ConvertTo-Json -Depth 6
    
    $TOKEN = $login.access_token
    if ($TOKEN) {
        Write-Host "`nToken reçu (premiers 50 caractères): $($TOKEN.Substring(0, [Math]::Min(50, $TOKEN.Length)))..." -ForegroundColor Green
    } else {
        Write-Host "❌ Pas de access_token dans la réponse" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "❌ Erreur de connexion: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.Exception.Response) {
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $responseBody = $reader.ReadToEnd()
        Write-Host "Réponse du serveur: $responseBody" -ForegroundColor Red
    }
    exit 1
}

# 2. Test de décodage du token (optionnel)
Write-Host "`n2. Test de décodage du token..." -ForegroundColor Yellow
try {
    # Découper le token en parties (header.payload.signature)
    $tokenParts = $TOKEN.Split('.')
    if ($tokenParts.Length -eq 3) {
        Write-Host "✅ Token JWT valide (3 parties)" -ForegroundColor Green
        
        # Décoder le header (base64)
        $header = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($tokenParts[0] + "=="))
        Write-Host "Header: $header" -ForegroundColor Cyan
        
        # Décoder le payload (base64)
        $payload = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($tokenParts[1] + "=="))
        Write-Host "Payload: $payload" -ForegroundColor Cyan
    } else {
        Write-Host "❌ Token JWT invalide (pas 3 parties)" -ForegroundColor Red
    }
} catch {
    Write-Host "⚠️ Impossible de décoder le token: $($_.Exception.Message)" -ForegroundColor Yellow
}

# 3. Test d'une requête authentifiée simple
Write-Host "`n3. Test d'une requête authentifiée..." -ForegroundColor Yellow
try {
    $Headers = @{ Authorization = "Bearer $TOKEN" }
    
    # Test avec un endpoint simple (health check)
    $health = Invoke-RestMethod `
        -Uri 'http://127.0.0.1:5000/api/health' `
        -Headers $Headers
    
    Write-Host "✅ Requête authentifiée réussie" -ForegroundColor Green
    $health | ConvertTo-Json -Depth 6
} catch {
    Write-Host "❌ Erreur requête authentifiée: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.Exception.Response) {
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $responseBody = $reader.ReadToEnd()
        Write-Host "Réponse du serveur: $responseBody" -ForegroundColor Red
    }
}

Write-Host "`n🎯 Debug terminé!" -ForegroundColor Green

