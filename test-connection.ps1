# test-connection.ps1 (ASCII-only)

$ErrorActionPreference = "Continue"

Write-Host "Testing Backend-Frontend connectivity"

# 1) Backend health
Write-Host ""
Write-Host "1) Testing Flask backend /api/health ..."
try {
  $res = Invoke-RestMethod -Uri "http://localhost:5000/api/health" -Method GET -TimeoutSec 5
  Write-Host "Backend OK: $($res.status)"
} catch {
  Write-Host "Backend ERROR: $($_.Exception.Message)"
  Write-Host "Start backend: cd IALaboratory-Server && python run.py"
}

# 2) Frontend root
Write-Host ""
Write-Host "2) Testing React frontend ..."
try {
  $resp = Invoke-WebRequest -Uri "http://localhost:5173" -Method GET -TimeoutSec 5
  Write-Host "Frontend status: $($resp.StatusCode)"
} catch {
  Write-Host "Frontend ERROR: $($_.Exception.Message)"
  Write-Host "Start frontend: cd IALaboratory-Client && npm run dev"
}

# 3) Auth smoke test (si routes existantes)
Write-Host ""
Write-Host "3) Testing auth (register + login) ..."
try {
  $payload = @{ email = "test@example.com"; password = "testpassword123" } | ConvertTo-Json

  $register = Invoke-RestMethod -Uri "http://localhost:5000/api/auth/register" `
             -Method POST -Body $payload -ContentType "application/json" -TimeoutSec 10
  Write-Host "Register response: $($register.message)"

  $login = Invoke-RestMethod -Uri "http://localhost:5000/api/auth/login" `
           -Method POST -Body $payload -ContentType "application/json" -TimeoutSec 10

  if ($login.access_token) {
    Write-Host "Login OK: token received"
  } else {
    Write-Host "Login WARN: no token in response"
  }
} catch {
  Write-Host "Auth test ERROR: $($_.Exception.Message)"
}

Write-Host ""
Write-Host "Done."

