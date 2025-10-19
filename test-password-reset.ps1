# Script de test pour le flux de réinitialisation de mot de passe
# Usage: .\test-password-reset.ps1

$ErrorActionPreference = "Continue"

Write-Host "Testing Password Reset Flow" -ForegroundColor Green

# Test 1: Demande de réinitialisation
Write-Host ""
Write-Host "1) Testing password reset request..." -ForegroundColor Yellow
try {
    $testEmail = "dabasiham00@gmail.com"
    $payload = @{ email = $testEmail } | ConvertTo-Json
    
    $response = Invoke-RestMethod -Uri "http://localhost:5000/api/auth/forgot" `
               -Method POST -Body $payload -ContentType "application/json" -TimeoutSec 10
    
    if ($response.status -eq "ok") {
        Write-Host "Password reset request OK: $($response.status)" -ForegroundColor Green
        Write-Host "Note: Check your email for the 6-digit code" -ForegroundColor Cyan
    } else {
        Write-Host "Password reset request failed: $($response)" -ForegroundColor Red
    }
} catch {
    Write-Host "Password reset request ERROR: $($_.Exception.Message)" -ForegroundColor Red
}

# Test 2: Test avec un code fictif (pour tester la validation)
Write-Host ""
Write-Host "2) Testing password reset with code..." -ForegroundColor Yellow
try {
    $testCode = "123456"
    $testPassword = "newpassword123"
    $payload = @{ 
        code = $testCode
        new_password = $testPassword 
    } | ConvertTo-Json
    
    $response = Invoke-RestMethod -Uri "http://localhost:5000/api/auth/reset" `
               -Method POST -Body $payload -ContentType "application/json" -TimeoutSec 10
    
    if ($response.status -eq "ok") {
        Write-Host "Password reset with code OK: $($response.status)" -ForegroundColor Green
    } else {
        Write-Host "Password reset with code response: $($response)" -ForegroundColor Yellow
    }
} catch {
    $errorMsg = $_.Exception.Message
    if ($errorMsg -like "*404*" -or $errorMsg -like "*Demande introuvable*") {
        Write-Host "Password reset with code: Expected error (code not found)" -ForegroundColor Yellow
    } else {
        Write-Host "Password reset with code ERROR: $errorMsg" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "Password reset flow test completed!" -ForegroundColor Green
Write-Host ""
Write-Host "To test the full flow:" -ForegroundColor Cyan
Write-Host "1. Go to: http://localhost:5173/forgot-password" -ForegroundColor White
Write-Host "2. Enter your email address" -ForegroundColor White
Write-Host "3. Check your email for the 6-digit code" -ForegroundColor White
Write-Host "4. Enter the code in the verification page" -ForegroundColor White
Write-Host "5. Set your new password" -ForegroundColor White

