# Test simplifié pour diagnostiquer le problème JWT
Write-Host "🔍 Test simplifié" -ForegroundColor Green

# 1. Connexion
Write-Host "`n1. Connexion..." -ForegroundColor Yellow
$loginBody = @{ email = 'admin@example.com'; password = 'admin1234' } | ConvertTo-Json
Write-Host "Body: $loginBody" -ForegroundColor Cyan

try {
    $login = Invoke-RestMethod `
        -Uri 'http://127.0.0.1:5000/api/auth/login' `
        -Method Post `
        -Body $loginBody `
        -ContentType 'application/json'
    
    Write-Host "✅ Connexion OK" -ForegroundColor Green
    Write-Host "Réponse:" -ForegroundColor Cyan
    $login | ConvertTo-Json -Depth 6
    
    $TOKEN = $login.access_token
    if (-not $TOKEN) {
        Write-Host "❌ Pas de access_token" -ForegroundColor Red
        exit 1
    }
    
    Write-Host "`nToken (50 premiers chars): $($TOKEN.Substring(0, [Math]::Min(50, $TOKEN.Length)))..." -ForegroundColor Green
    
} catch {
    Write-Host "❌ Erreur connexion: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# 2. Test endpoint simple
Write-Host "`n2. Test endpoint simple..." -ForegroundColor Yellow
try {
    $Headers = @{ Authorization = "Bearer $TOKEN" }
    
    # Test health check
    $health = Invoke-RestMethod `
        -Uri 'http://127.0.0.1:5000/api/health' `
        -Headers $Headers
    
    Write-Host "✅ Health check OK" -ForegroundColor Green
    $health | ConvertTo-Json -Depth 6
    
} catch {
    Write-Host "❌ Erreur health check: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.Exception.Response) {
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $responseBody = $reader.ReadToEnd()
        Write-Host "Réponse: $responseBody" -ForegroundColor Red
    }
}

Write-Host "`n🎯 Test terminé!" -ForegroundColor Green

