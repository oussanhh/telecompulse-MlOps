<#
.SYNOPSIS
    Affiche l'état des interfaces de démonstration TelecomPulse Morocco.
.DESCRIPTION
    Vérifie Docker Compose (:3000 / :8000), MLflow UI (:5000), Prefect (:4200)
    et le cluster Kubernetes Kind (:30080) s'il est déjà actif.
#>
[CmdletBinding()]
param()

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$StateFile = Join-Path $env:TEMP "telecompulse-demo-state.json"

function Get-HttpStatusSummary {
    param([string]$Url, [int]$TimeoutSec = 3)
    try {
        $resp = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec $TimeoutSec -ErrorAction Stop
        return @{ ok = ($resp.StatusCode -ge 200 -and $resp.StatusCode -lt 400); code = $resp.StatusCode; body = $resp.Content }
    } catch {
        return @{ ok = $false; code = 0; body = $null }
    }
}

function Get-PortOwner {
    param([int]$Port)
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($conn) { return [int]$conn.OwningProcess }
    return $null
}

Write-Host "---------------- ÉTAT DES SERVICES DÉMO ----------------" -ForegroundColor Cyan

# Application Compose (:3000) + API (:8000)
$appCheck = Get-HttpStatusSummary -Url "http://127.0.0.1:3000/health"
$apiCheck = Get-HttpStatusSummary -Url "http://127.0.0.1:8000/health"
$mlflowRegistry = "inconnu"
if ($apiCheck.ok -and $apiCheck.body) {
    try {
        $json = $apiCheck.body | ConvertFrom-Json
        $mlflowRegistry = $json.mlflow_registry
    } catch { }
}

if ($appCheck.ok) {
    Write-Host ("  [ACTIF]        Application Web (Compose) : http://localhost:3000 (Swagger: /docs)") -ForegroundColor Green
} else {
    Write-Host ("  [INDISPONIBLE] Application Web (Compose) : http://localhost:3000") -ForegroundColor Red
}

if ($apiCheck.ok) {
    Write-Host ("  [ACTIF]        API Backend FastAPI       : http://localhost:8000 (Registry: $mlflowRegistry)") -ForegroundColor Green
} else {
    Write-Host ("  [INDISPONIBLE] API Backend FastAPI       : http://localhost:8000") -ForegroundColor Red
}

# MLflow UI (:5000)
$mlflowCheck = Get-HttpStatusSummary -Url "http://127.0.0.1:5000/api/2.0/mlflow/registered-models/search"
if ($mlflowCheck.ok) {
    $mlCount = 0
    try { $mlCount = ($mlflowCheck.body | ConvertFrom-Json).registered_models.Count } catch { }
    Write-Host ("  [ACTIF]        MLflow Tracking & UI      : http://localhost:5000 ($mlCount modèles)") -ForegroundColor Green
} else {
    Write-Host ("  [INDISPONIBLE] MLflow Tracking & UI      : http://localhost:5000") -ForegroundColor Yellow
}

# Prefect UI (:4200)
$prefectCheck = Get-HttpStatusSummary -Url "http://127.0.0.1:4200/api/health"
if ($prefectCheck.ok) {
    $pid4200 = Get-PortOwner -Port 4200
    Write-Host ("  [ACTIF]        Prefect Server UI         : http://localhost:4200 (PID $pid4200)") -ForegroundColor Green
} else {
    Write-Host ("  [INDISPONIBLE] Prefect Server UI         : http://localhost:4200") -ForegroundColor Yellow
}

# Kubernetes Kind (:30080) - lecture seule uniquement
$kindCheck = Get-HttpStatusSummary -Url "http://127.0.0.1:30080/health" -TimeoutSec 2
if ($kindCheck.ok) {
    Write-Host ("  [ACTIF]        Kubernetes Kind (existant): http://localhost:30080") -ForegroundColor Cyan
} else {
    Write-Host ("  [INACTIF]      Kubernetes Kind           : http://localhost:30080 (non démarré par la démo)") -ForegroundColor DarkGray
}

if (Test-Path $StateFile) {
    try {
        $st = Get-Content $StateFile -Raw | ConvertFrom-Json
        Write-Host ("  État enregistré : mlflow_container=$($st.mlflow_container) | mlflow_pid=$($st.mlflow_pid) | prefect_pid=$($st.prefect_pid)") -ForegroundColor Gray
    } catch { }
}
Write-Host "--------------------------------------------------------" -ForegroundColor Cyan
