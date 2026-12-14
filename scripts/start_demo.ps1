<#
.SYNOPSIS
    Démarre le mode démonstration complet de TelecomPulse Morocco sous Windows.
.DESCRIPTION
    1. Vérifie Docker Desktop, Python venv et la base MLflow locale.
    2. Démarre Docker Compose (Frontend Nginx :3000 + API FastAPI :8000) sans toucher aux volumes.
    3. Démarre MLflow UI (:5000) sur sqlite:///mlruns/mlflow.db et ./mlartifacts.
    4. Démarre Prefect Server (:4200) si disponible/non occupé.
    5. Affiche l'état complet (y compris Kind :30080 s'il est déjà actif) et ouvre le navigateur.
#>
[CmdletBinding()]
param(
    [switch]$NoBrowser,
    [switch]$SkipPrefect,
    [int]$TimeoutSeconds = 90
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$PythonExe = Join-Path $RepoRoot "venv\Scripts\python.exe"
$MlflowDb = Join-Path $RepoRoot "mlruns\mlflow.db"
$StateFile = Join-Path $env:TEMP "telecompulse-demo-state.json"
$MlflowOut = Join-Path $env:TEMP "telecompulse-mlflow-demo.out.log"
$MlflowErr = Join-Path $env:TEMP "telecompulse-mlflow-demo.err.log"
$PrefectOut = Join-Path $env:TEMP "telecompulse-prefect-demo.out.log"
$PrefectErr = Join-Path $env:TEMP "telecompulse-prefect-demo.err.log"

function Test-HttpOk {
    param([string]$Url, [int]$TimeoutSec = 3)
    try {
        $resp = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec $TimeoutSec -ErrorAction Stop
        return ($resp.StatusCode -ge 200 -and $resp.StatusCode -lt 400)
    } catch {
        return $false
    }
}

function Get-ListeningPid {
    param([int]$Port)
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($conn) { return [int]$conn.OwningProcess }
    return $null
}

function Wait-HttpReady {
    param([string]$Url, [string]$Label, [int]$MaxSeconds = 60, [int]$ProcessId = 0)
    $deadline = (Get-Date).AddSeconds($MaxSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-HttpOk -Url $Url -TimeoutSec 3) {
            return $true
        }
        if ($ProcessId -gt 0 -and -not (Get-Process -Id $ProcessId -ErrorAction SilentlyContinue)) {
            Write-Host "[ERREUR] Le processus $Label (PID $ProcessId) s'est arrêté prématurément." -ForegroundColor Red
            return $false
        }
        Start-Sleep -Seconds 2
    }
    return $false
}

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " TelecomPulse Morocco - Demarrage du Mode Demonstration" -ForegroundColor Cyan
Write-Host " Racine : $RepoRoot" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Prérequis locaux
if (-not (Test-Path $PythonExe)) {
    Write-Host "[ERREUR] Environnement virtuel introuvable : $PythonExe" -ForegroundColor Red
    exit 1
}
if (-not (Test-Path $MlflowDb)) {
    Write-Host "[ERREUR] Base MLflow SQLite introuvable : $MlflowDb" -ForegroundColor Red
    exit 1
}

docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERREUR] Docker Desktop ne répond pas. Lancez Docker Desktop puis réessayez." -ForegroundColor Red
    exit 1
}

Push-Location $RepoRoot
try {
    docker compose config --quiet *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERREUR] Configuration docker-compose.yml invalide." -ForegroundColor Red
        exit 1
    }

    # Vérifier si Kind tourne déjà sans le démarrer ni le modifier
    if (Test-HttpOk -Url "http://127.0.0.1:30080/health" -TimeoutSec 2) {
        Write-Host "[INFO] Cluster Kubernetes Kind déjà actif sur http://localhost:30080 (préservé, non redémarré)." -ForegroundColor Yellow
    }

    # 2. Docker Compose (ports 3000 & 8000)
    $composeRunning = @(docker compose ps -q 2>$null)
    if ($composeRunning.Count -eq 0) {
        foreach ($p in @(3000, 8000)) {
            $busyPid = Get-ListeningPid -Port $p
            if ($busyPid) {
                Write-Host "[ERREUR] Le port $p requis par Docker Compose est déjà occupé (PID $busyPid)." -ForegroundColor Red
                Write-Host "         Libérez ce port ou vérifiez les processus en cours avant de relancer." -ForegroundColor Yellow
                exit 1
            }
        }
    }

    Write-Host "[1/3] Démarrage de Docker Compose (API :8000 + Frontend :3000)..." -ForegroundColor White
    docker compose up -d
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERREUR] Échec de 'docker compose up -d'." -ForegroundColor Red
        exit 1
    }

    Write-Host "      Attente de disponibilité de l'API et du Frontend..." -ForegroundColor Gray
    if (-not (Wait-HttpReady -Url "http://127.0.0.1:8000/health" -Label "API FastAPI" -MaxSeconds $TimeoutSeconds)) {
        Write-Host "[ERREUR] Le backend API ne répond pas sur http://localhost:8000/health après ${TimeoutSeconds}s." -ForegroundColor Red
        Write-Host "         Consultez : docker compose logs api" -ForegroundColor Yellow
        exit 1
    }
    if (-not (Wait-HttpReady -Url "http://127.0.0.1:3000/health" -Label "Frontend Nginx" -MaxSeconds 45)) {
        Write-Host "[ERREUR] Le frontend Nginx ne répond pas sur http://localhost:3000/health." -ForegroundColor Red
        Write-Host "         Consultez : docker compose logs frontend" -ForegroundColor Yellow
        exit 1
    }
    Write-Host "[OK] Application Web prête sur http://localhost:3000 (API /docs accessible)" -ForegroundColor Green

    # Charger l'état existant si présent
    $state = @{
        repo_root = $RepoRoot
        mlflow_pid = $null
        mlflow_container = $null
        prefect_pid = $null
        started_at = (Get-Date).ToString("o")
    }
    if (Test-Path $StateFile) {
        try {
            $prev = Get-Content $StateFile -Raw | ConvertFrom-Json
            if ($prev.mlflow_pid) { $state.mlflow_pid = $prev.mlflow_pid }
            if ($prev.mlflow_container) { $state.mlflow_container = $prev.mlflow_container }
            if ($prev.prefect_pid) { $state.prefect_pid = $prev.prefect_pid }
        } catch { }
    }

    # 3. MLflow UI (:5000) - API réelle vérifiée (registered-models/search)
    Write-Host "[2/3] Vérification / démarrage de MLflow UI (:5000)..." -ForegroundColor White
    $mlflowApiUrl = "http://127.0.0.1:5000/api/2.0/mlflow/registered-models/search"
    if (Test-HttpOk -Url $mlflowApiUrl -TimeoutSec 3) {
        Write-Host "[OK] MLflow UI déjà actif sur http://localhost:5000" -ForegroundColor Green
    } else {
        $busy5000 = Get-ListeningPid -Port 5000
        if ($busy5000) {
            Write-Host "[AVERTISSEMENT] Port 5000 déjà occupé par le PID $busy5000 (MLflow UI non démarré)." -ForegroundColor Yellow
        } else {
            docker image inspect telecompulse-api:latest *> $null
            if ($LASTEXITCODE -eq 0) {
                $repoPosix = $RepoRoot -replace "\\", "/"
                docker rm -f telecompulse-mlflow-ui *> $null
                $null = docker run -d --rm --name telecompulse-mlflow-ui `
                    -p "127.0.0.1:5000:5000" `
                    -v "${repoPosix}/mlruns:/app/mlruns" `
                    -v "${repoPosix}/mlartifacts:/app/mlartifacts" `
                    telecompulse-api:latest `
                    mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db --default-artifact-root ./mlartifacts --host 0.0.0.0 --port 5000
                if ($LASTEXITCODE -eq 0 -and (Wait-HttpReady -Url $mlflowApiUrl -Label "MLflow UI" -MaxSeconds 40)) {
                    $state.mlflow_container = "telecompulse-mlflow-ui"
                    $state.mlflow_pid = $null
                    Write-Host "[OK] MLflow UI prêt sur http://localhost:5000 (conteneur telecompulse-mlflow-ui)" -ForegroundColor Green
                } else {
                    Write-Host "[AVERTISSEMENT] Le conteneur MLflow UI n'a pas répondu dans le délai imparti." -ForegroundColor Yellow
                }
            } else {
                $mlflowArgs = @(
                    "-m", "mlflow", "ui",
                    "--backend-store-uri", "sqlite:///mlruns/mlflow.db",
                    "--default-artifact-root", "./mlartifacts",
                    "--host", "127.0.0.1",
                    "--port", "5000"
                )
                $mlflowProc = Start-Process -FilePath $PythonExe -ArgumentList $mlflowArgs `
                    -WorkingDirectory $RepoRoot -WindowStyle Hidden `
                    -RedirectStandardOutput $MlflowOut -RedirectStandardError $MlflowErr -PassThru
                $state.mlflow_pid = $mlflowProc.Id
                if (Wait-HttpReady -Url $mlflowApiUrl -Label "MLflow UI" -MaxSeconds 40 -ProcessId $mlflowProc.Id) {
                    Write-Host "[OK] MLflow UI prêt sur http://localhost:5000 (PID $($mlflowProc.Id))" -ForegroundColor Green
                } else {
                    Write-Host "[AVERTISSEMENT] MLflow UI n'a pas répondu correctement sur $mlflowApiUrl. Log : $MlflowErr" -ForegroundColor Yellow
                }
            }
        }
    }

    # 4. Prefect Server (:4200)
    if (-not $SkipPrefect) {
        Write-Host "[3/3] Vérification / démarrage du serveur Prefect (:4200)..." -ForegroundColor White
        if (Test-HttpOk -Url "http://127.0.0.1:4200/api/health" -TimeoutSec 2) {
            Write-Host "[OK] Prefect UI déjà actif sur http://localhost:4200" -ForegroundColor Green
        } else {
            $busy4200 = Get-ListeningPid -Port 4200
            if ($busy4200) {
                Write-Host "[AVERTISSEMENT] Port 4200 déjà occupé par le PID $busy4200 (Prefect Server non démarré)." -ForegroundColor Yellow
            } else {
                $env:PREFECT_API_URL = "http://127.0.0.1:4200/api"
                $prefectArgs = @("-m", "prefect", "server", "start", "--host", "127.0.0.1", "--port", "4200")
                $prefectProc = Start-Process -FilePath $PythonExe -ArgumentList $prefectArgs `
                    -WorkingDirectory $RepoRoot -WindowStyle Hidden `
                    -RedirectStandardOutput $PrefectOut -RedirectStandardError $PrefectErr -PassThru
                $state.prefect_pid = $prefectProc.Id
                if (Wait-HttpReady -Url "http://127.0.0.1:4200/api/health" -Label "Prefect Server" -MaxSeconds 45 -ProcessId $prefectProc.Id) {
                    Write-Host "[OK] Prefect Server prêt sur http://localhost:4200 (PID $($prefectProc.Id))" -ForegroundColor Green
                } else {
                    Write-Host "[AVERTISSEMENT] Prefect Server n'a pas répondu dans le délai imparti. Log : $PrefectErr" -ForegroundColor Yellow
                }
            }
        }
    }

    $state | ConvertTo-Json | Set-Content -Path $StateFile -Encoding UTF8

    Write-Host ""
    & (Join-Path $PSScriptRoot "status_demo.ps1")

    if (-not $NoBrowser) {
        Write-Host "Ouverture automatique des interfaces disponibles dans le navigateur..." -ForegroundColor Cyan
        if (Test-HttpOk -Url "http://127.0.0.1:3000/" -TimeoutSec 2) { Start-Process "http://localhost:3000" }
        if (Test-HttpOk -Url "http://127.0.0.1:5000/api/2.0/mlflow/registered-models/search" -TimeoutSec 2) { Start-Process "http://localhost:5000" }
        if (Test-HttpOk -Url "http://127.0.0.1:4200/api/health" -TimeoutSec 2) { Start-Process "http://localhost:4200" }
    }
} finally {
    Pop-Location
}
