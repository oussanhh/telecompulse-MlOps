<#
.SYNOPSIS
    Arrête proprement le mode démonstration de TelecomPulse Morocco.
.DESCRIPTION
    Arrête les processus MLflow UI et Prefect Server lancés par start_demo.ps1
    ainsi que Docker Compose via `docker compose down` (SANS `-v`).
    Ne supprime aucune donnée, aucun modèle, aucun volume ni le cluster Kind.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$StateFile = Join-Path $env:TEMP "telecompulse-demo-state.json"

function Stop-TrackedProcessTree {
    param([int]$TargetPid, [string]$ExpectedToken, [string]$Label)
    if ($TargetPid -le 0) { return }
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId = $TargetPid" -ErrorAction SilentlyContinue
    if (-not $proc) {
        Write-Host "[INFO] $Label (PID $TargetPid) déjà arrêté." -ForegroundColor Gray
        return
    }
    if ($proc.CommandLine -and ($proc.CommandLine -notlike "*$ExpectedToken*")) {
        Write-Host "[AVERTISSEMENT] Le PID $TargetPid ne correspond plus à $Label ; arrêt ignoré." -ForegroundColor Yellow
        return
    }
    & taskkill.exe /PID $TargetPid /T /F *> $null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] $Label (PID $TargetPid) arrêté." -ForegroundColor Green
    } else {
        Write-Host "[AVERTISSEMENT] Impossible d'arrêter $Label (PID $TargetPid)." -ForegroundColor Yellow
    }
}

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " TelecomPulse Morocco - Arret du Mode Demonstration" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Arrêter MLflow et Prefect lancés par start_demo.ps1
if (Test-Path $StateFile) {
    try {
        $state = Get-Content $StateFile -Raw | ConvertFrom-Json
        if ($state.mlflow_container) {
            docker stop $state.mlflow_container *> $null
            if ($LASTEXITCODE -eq 0) {
                Write-Host "[OK] MLflow UI (:5000) (conteneur $($state.mlflow_container)) arrêté." -ForegroundColor Green
            }
        }
        if ($state.mlflow_pid) {
            Stop-TrackedProcessTree -TargetPid ([int]$state.mlflow_pid) -ExpectedToken "mlflow" -Label "MLflow UI (:5000)"
        }
        if ($state.prefect_pid) {
            Stop-TrackedProcessTree -TargetPid ([int]$state.prefect_pid) -ExpectedToken "prefect" -Label "Prefect Server (:4200)"
        }
    } catch {
        Write-Host "[AVERTISSEMENT] Lecture de $StateFile impossible : $_" -ForegroundColor Yellow
    }
    Remove-Item -Path $StateFile -Force -ErrorAction SilentlyContinue
} else {
    $runningMlflowContainer = docker ps -q --filter "name=^telecompulse-mlflow-ui$" 2>$null
    if ($runningMlflowContainer) {
        docker stop telecompulse-mlflow-ui *> $null
        Write-Host "[OK] Conteneur MLflow UI (:5000) arrêté." -ForegroundColor Green
    } else {
        Write-Host "[INFO] Aucun processus MLflow/Prefect suivi par start_demo.ps1." -ForegroundColor Gray
    }
}

# 2. Arrêter Docker Compose SANS -v (préservation totale des données et volumes)
Push-Location $RepoRoot
try {
    docker info *> $null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Arrêt de Docker Compose (sans suppression des volumes)..." -ForegroundColor White
        docker compose down
        if ($LASTEXITCODE -eq 0) {
            Write-Host "[OK] Docker Compose arrêté (données et mlruns/ préservés)." -ForegroundColor Green
        } else {
            Write-Host "[AVERTISSEMENT] 'docker compose down' a retourné un code non nul ($LASTEXITCODE)." -ForegroundColor Yellow
        }
    } else {
        Write-Host "[AVERTISSEMENT] Docker Desktop indisponible : arrêt Docker Compose ignoré." -ForegroundColor Yellow
    }
} finally {
    Pop-Location
}

Write-Host ""
& (Join-Path $PSScriptRoot "status_demo.ps1")
