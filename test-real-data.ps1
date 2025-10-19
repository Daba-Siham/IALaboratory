# Script de test pour vérifier que le frontend utilise les vraies données du backend
# Usage: .\test-real-data.ps1

$ErrorActionPreference = "Continue"

Write-Host "Testing Real Data Integration" -ForegroundColor Green

# Test 1: Vérifier que le backend répond
Write-Host ""
Write-Host "1) Testing backend connectivity..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "http://localhost:5000/api/health" -Method GET -TimeoutSec 5
    Write-Host "Backend OK: $($response.status)" -ForegroundColor Green
} catch {
    Write-Host "Backend ERROR: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Start backend: cd IALaboratory-Server && python run.py" -ForegroundColor Cyan
    exit 1
}

# Test 2: Test d'authentification
Write-Host ""
Write-Host "2) Testing authentication..." -ForegroundColor Yellow
try {
    $testUser = @{
        email = "test@example.com"
        password = "testpassword123"
    } | ConvertTo-Json
    
    $loginResponse = Invoke-RestMethod -Uri "http://localhost:5000/api/auth/login" -Method POST -Body $testUser -ContentType "application/json" -TimeoutSec 10
    
    if ($loginResponse.access_token) {
        Write-Host "Authentication OK: Token received" -ForegroundColor Green
        $token = $loginResponse.access_token
    } else {
        Write-Host "Authentication WARN: No token received" -ForegroundColor Yellow
        $token = $null
    }
} catch {
    Write-Host "Authentication ERROR: $($_.Exception.Message)" -ForegroundColor Red
    $token = $null
}

# Test 3: Test des datasets (si authentifié)
if ($token) {
    Write-Host ""
    Write-Host "3) Testing datasets API..." -ForegroundColor Yellow
    try {
        $headers = @{ Authorization = "Bearer $token" }
        $datasets = Invoke-RestMethod -Uri "http://localhost:5000/api/datasets" -Method GET -Headers $headers -TimeoutSec 10
        Write-Host "Datasets API OK: $($datasets.Count) datasets found" -ForegroundColor Green
    } catch {
        Write-Host "Datasets API ERROR: $($_.Exception.Message)" -ForegroundColor Red
    }
}

# Test 4: Test des demandes d'entraînement (si authentifié)
if ($token) {
    Write-Host ""
    Write-Host "4) Testing training requests API..." -ForegroundColor Yellow
    try {
        $headers = @{ Authorization = "Bearer $token" }
        $requests = Invoke-RestMethod -Uri "http://localhost:5000/api/requests?mine=1" -Method GET -Headers $headers -TimeoutSec 10
        Write-Host "Training requests API OK: $($requests.Count) requests found" -ForegroundColor Green
    } catch {
        Write-Host "Training requests API ERROR: $($_.Exception.Message)" -ForegroundColor Red
    }
}

# Test 5: Test des notifications (si authentifié)
if ($token) {
    Write-Host ""
    Write-Host "5) Testing notifications API..." -ForegroundColor Yellow
    try {
        $headers = @{ Authorization = "Bearer $token" }
        $notifications = Invoke-RestMethod -Uri "http://localhost:5000/api/notifications" -Method GET -Headers $headers -TimeoutSec 10
        Write-Host "Notifications API OK: $($notifications.total) notifications found" -ForegroundColor Green
    } catch {
        Write-Host "Notifications API ERROR: $($_.Exception.Message)" -ForegroundColor Red
    }
}

# Test 6: Test des modèles disponibles
Write-Host ""
Write-Host "6) Testing available models API..." -ForegroundColor Yellow
try {
    $headers = @{}
    if ($token) { $headers.Authorization = "Bearer $token" }
    
    $models = Invoke-RestMethod -Uri "http://localhost:5000/api/requests/models" -Method GET -Headers $headers -TimeoutSec 10
    Write-Host "Models API OK: $($models.Count) models available" -ForegroundColor Green
} catch {
    Write-Host "Models API ERROR: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""
Write-Host "Real data integration test completed!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Start frontend: cd IALaboratory-Client && npm run dev" -ForegroundColor White
Write-Host "2. Login with test credentials" -ForegroundColor White
Write-Host "3. Test dataset upload and management" -ForegroundColor White
Write-Host "4. Test training request creation" -ForegroundColor White
Write-Host "5. Test admin dashboard with real data" -ForegroundColor White

