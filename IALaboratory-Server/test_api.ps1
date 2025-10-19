# Script de test complet pour l'API IA Laboratory
# Usage: .\test_api.ps1 -CsvPath "C:\chemin\vers\data.csv"

param(
  [string]$CsvPath = "C:\Users\HP\Desktop\ENIADB\stage 1\data.csv",
  [string]$BaseUrl = "http://127.0.0.1:5000"
)

$ErrorActionPreference = 'Stop'
Write-Host "🚀 Test de l'API IA Laboratory" -ForegroundColor Green

# --- 0. Pré-checks ---------------------------------------------------------
if (-not (Test-Path $CsvPath)) {
  Write-Host "❌ Fichier non trouvé: $CsvPath" -ForegroundColor Red
  exit 1
}

function Show-HttpError($err) {
  if ($err.Exception.Response) {
    $reader = New-Object System.IO.StreamReader($err.Exception.Response.GetResponseStream())
    Write-Host ($reader.ReadToEnd()) -ForegroundColor Red
  } else {
    Write-Host $err.Exception.Message -ForegroundColor Red
  }
}

# --- 1. Connexion ----------------------------------------------------------
Write-Host "`n1. Connexion..." -ForegroundColor Yellow
try {
  $login = Invoke-RestMethod -Uri 'http://127.0.0.1:5000/api/auth/login' `
    -Method Post -Body (@{ email='admin@example.com'; password='admin1234'} | ConvertTo-Json) `
    -ContentType 'application/json'
  $TOKEN = $login.access_token
  if (-not $TOKEN) { throw "Pas de access_token dans la réponse" }
  $Headers = @{ Authorization = "Bearer $TOKEN" }
  Write-Host "✅ Connexion réussie" -ForegroundColor Green
} catch {
  Write-Host "❌ Erreur de connexion" -ForegroundColor Red
  if ($_.Exception.Response) {
    $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
    $reader.ReadToEnd() | Write-Host
  } else {
    $_.Exception.Message | Write-Host
  }
  exit 1
}


# --- 2. Upload dataset -----------------------------------------------------
Write-Host "`n2. Upload du dataset..." -ForegroundColor Yellow

if (-not (Test-Path $CsvPath)) {
  Write-Host "❌ Fichier non trouvé: $CsvPath" -ForegroundColor Red
  exit 1
}

# forcer l'exécutable natif et gérer les espaces dans le chemin
$curl = Get-Command curl.exe -ErrorAction SilentlyContinue
if ($curl) {
  try {
    $csvEscaped = $CsvPath.Replace('"','\"')
    $respText = & $curl.Source -X POST `
      -H "Authorization: Bearer $TOKEN" `
      -F "name=mon_dataset" `
      -F "file=@`"$csvEscaped`"" `
      "http://127.0.0.1:5000/api/datasets/upload"

    $dsResp = $respText | ConvertFrom-Json
    $GLOBAL:DATASET_ID = $dsResp.dataset_id
    if (-not $GLOBAL:DATASET_ID) { throw "Réponse inattendue: $respText" }
    Write-Host "✅ Dataset uploadé. ID: $GLOBAL:DATASET_ID" -ForegroundColor Green
  } catch {
    Write-Host "❌ Erreur avec curl.exe: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
  }
} else {
  Write-Host "❌ curl.exe introuvable. Utilise l'Option B (PowerShell pur)." -ForegroundColor Red
  exit 1
}
# 2.b Définir la colonne cible (ex: dernier header du CSV)
$header = (Get-Content $CsvPath -TotalCount 1)
$cols = $header -split ','
$target = $cols[-1].Trim()     # adapte si ta cible a un autre nom

Write-Host "`n2.b Définition de la cible ($target)..." -ForegroundColor Yellow
try {
  $setTargetBody = @{ target_col = $target } | ConvertTo-Json
  $setTarget = Invoke-RestMethod `
      -Uri "$BaseUrl/api/datasets/$DATASET_ID/target" `
      -Method Post `
      -Headers $Headers `
      -Body $setTargetBody `
      -ContentType 'application/json'
  Write-Host "✅ Cible définie: $($setTarget.target_col)" -ForegroundColor Green
} catch {
  Write-Host "❌ Erreur set target:" -ForegroundColor Red
  Show-HttpError $_
  exit 1
}


# --- 3. Analyse dataset ----------------------------------------------------
Write-Host "`n3. Analyse du dataset..." -ForegroundColor Yellow
try {
  $info = Invoke-RestMethod -Uri "$BaseUrl/api/datasets/$DATASET_ID/analyze" -Method Post -Headers $Headers
  Write-Host "✅ Analyse terminée" -ForegroundColor Green
  $info | ConvertTo-Json -Depth 6
} catch {
  Write-Host "❌ Erreur d'analyse:" -ForegroundColor Red
  Show-HttpError $_
}

# --- 3.5. Récupérer les modèles disponibles ---------------------------------
Write-Host "`n3.5. Récupération des modèles disponibles..." -ForegroundColor Yellow
try {
  $models = Invoke-RestMethod -Uri "$BaseUrl/api/requests/models" -Headers $Headers -Method Get
  Write-Host "✅ Modèles disponibles:" -ForegroundColor Green
  $models | ForEach-Object { Write-Host "  ID: $($_.model_id) - $($_.name) ($($_.task_type))" -ForegroundColor Cyan }
  
  # Prendre le premier modèle disponible
  $MODEL_ID = $models[0].model_id
  Write-Host "✅ Utilisation du modèle ID: $MODEL_ID ($($models[0].name))" -ForegroundColor Green
} catch {
  Write-Host "❌ Erreur récupération modèles:" -ForegroundColor Red
  Show-HttpError $_
  exit 1
}

# --- 4. Créer TrainingRequest ---------------------------------------------
# --- 4. Création d'une demande d'entraînement ---
$null = Invoke-RestMethod -Uri "$BaseUrl/api/requests/models" -Headers $Headers -Method Get
Write-Host "`n4. Création d'une demande d'entraînement..." -ForegroundColor Yellow
try {
  # Vérifier que le token est encore valide en refaisant un appel simple
  $null = Invoke-RestMethod -Uri "$BaseUrl/api/requests/models" -Headers $Headers -Method Get

  Write-Host "✅ Token encore valide" -ForegroundColor Green
  
  $reqBody = @{
    dataset_id          = $DATASET_ID
    optimization_method = 'grid'             # 'none' | 'grid' | 'random'
    cross_validation    = $false
    cv_folds            = 3                  # ignoré si cross_validation=false (ok)
    n_iter_random       = 10                 # utile seulement si random
    models = @(
      @{ model_id = $MODEL_ID; use_default_hyperparams = $true }  # <--- Utilise l'ID récupéré
    )
  } | ConvertTo-Json -Depth 8

  Write-Host "Payload envoyé:" -ForegroundColor Cyan
  Write-Host $reqBody -ForegroundColor Gray

  $req = Invoke-RestMethod -Uri "$BaseUrl/api/requests" `
                         -Method Post -Headers $Headers `
                         -Body $reqBody -ContentType 'application/json'

  $REQUEST_ID = $req.request_id
  if (-not $REQUEST_ID) { throw "request_id absent de la réponse." }
  Write-Host "✅ Demande créée. ID: $REQUEST_ID" -ForegroundColor Green
} catch {
  Write-Host "❌ Erreur création demande:" -ForegroundColor Red
  if ($_.Exception.Response) {
    $resp = $_.Exception.Response
    Write-Host "Status: $($resp.StatusCode) $([int]$resp.StatusCode)" -ForegroundColor Red
    $reader = New-Object System.IO.StreamReader($resp.GetResponseStream())
    $body = $reader.ReadToEnd()
    if ($body) { Write-Host "Body: $body" -ForegroundColor Red }
  } else {
    Write-Host $_.Exception.Message -ForegroundColor Red
  }
  exit 1
}


# --- 5. Récupérer l'ID du modèle de la demande ----------------------------
Write-Host "`n5. Récupération des modèles de la demande..." -ForegroundColor Yellow
try {
  # Récupérer les détails de la demande pour obtenir les request_model_id
  $requestModels = Invoke-RestMethod -Uri "$BaseUrl/api/requests/$REQUEST_ID/models" -Headers $Headers
  $REQUEST_MODEL_ID = ($requestModels.models | Select-Object -First 1).request_model_id

  if (-not $REQUEST_MODEL_ID) { throw "request_model_id absent." }
  Write-Host "✅ Modèle récupéré. ID: $REQUEST_MODEL_ID" -ForegroundColor Green
} catch {
  Write-Host "❌ Erreur récupération modèle:" -ForegroundColor Red
  Show-HttpError $_
  exit 1
}

# --- 6. Démarrer l'entraînement (sync) ------------------------------------
Write-Host "`n6. Démarrage de l'entraînement..." -ForegroundColor Yellow
try {
  $sync = Invoke-RestMethod -Uri "$BaseUrl/api/training/requests/$REQUEST_ID/run?mode=sync" -Method Post -Headers $Headers
  Write-Host "✅ Entraînement terminé" -ForegroundColor Green
  $sync | ConvertTo-Json -Depth 6
} catch {
  Write-Host "❌ Erreur entraînement:" -ForegroundColor Red
  Show-HttpError $_
}

# --- 7. Consulter les résultats -------------------------------------------
Write-Host "`n7. Consultation des résultats..." -ForegroundColor Yellow
try {
  $results = Invoke-RestMethod -Uri "$BaseUrl/api/training/models/$REQUEST_MODEL_ID/results" -Headers $Headers
  Write-Host "✅ Résultats récupérés" -ForegroundColor Green
  $results | ConvertTo-Json -Depth 10
} catch {
  Write-Host "❌ Erreur récupération résultats:" -ForegroundColor Red
  Show-HttpError $_
}

Write-Host "`n🎉 Test terminé!" -ForegroundColor Green
