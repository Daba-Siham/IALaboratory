# start-dev.ps1

$ErrorActionPreference = "Stop"
Write-Host "Starting IALaboratory dev environment"

$root      = Split-Path -Parent $MyInvocation.MyCommand.Path
$serverDir = Join-Path $root "IALaboratory-Server"
$clientDir = Join-Path $root "IALaboratory-Client"

try { python --version | Out-Null; Write-Host "Python OK" } catch { Write-Error "Python introuvable"; exit 1 }
try { node --version   | Out-Null; Write-Host "Node.js OK" } catch { Write-Error "Node.js introuvable"; exit 1 }
try { npm --version    | Out-Null; Write-Host "npm OK" } catch { Write-Error "npm introuvable"; exit 1 }

# --- Backend via venv si présent ---
$venvPython = Join-Path $serverDir ".venv\Scripts\python.exe"
if (Test-Path $venvPython) {
  $pythonExe = $venvPython
} else {
  $pythonExe = "python"
}

Write-Host "Starting Flask backend..."
Start-Process -FilePath "powershell.exe" `
  -ArgumentList "-NoExit", "-Command", "$pythonExe run.py" `
  -WorkingDirectory $serverDir

Start-Sleep -Seconds 3

Write-Host "Starting React frontend..."
Start-Process -FilePath "powershell.exe" `
  -ArgumentList "-NoExit", "-Command", "npm run dev" `
  -WorkingDirectory $clientDir

Write-Host "Backend: http://localhost:5000"
Write-Host "Frontend: http://localhost:5173"
Write-Host "Health:   http://localhost:5000/api/health"

