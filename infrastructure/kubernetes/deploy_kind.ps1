# TelecomPulse Morocco — Kind deployment script (PowerShell)
# Prerequisites: Docker Desktop, kubectl, kind
#
# Can be invoked from any working directory; resolves project root dynamically.

param(
    [switch]$GenerateConfigOnly
)

$ErrorActionPreference = "Stop"
$CLUSTER_NAME = "telecompulse-cluster"
$NAMESPACE = "telecompulse"

$k8sDir = $PSScriptRoot
$repoRoot = (Resolve-Path (Join-Path $k8sDir "..\..")).Path
$repoRootPosix = $repoRoot -replace '\\', '/'

$kindTemplatePath = Join-Path $k8sDir "kind-config.yaml"
$kindGeneratedPath = Join-Path $k8sDir ".kind-config.generated.yaml"
$secretsFilePath = Join-Path $k8sDir "secrets.yaml"

Write-Host "=== TelecomPulse Morocco — Kind Deployment ===" -ForegroundColor Cyan
Write-Host "Racine du dépôt détectée : $repoRoot" -ForegroundColor Gray

# Verify required persistent directories exist before mounting into Kind
foreach ($sub in @("mlruns", "mlartifacts", "data")) {
    $fullSub = Join-Path $repoRoot $sub
    if (-not (Test-Path $fullSub)) {
        throw "Répertoire persistant manquant : $fullSub"
    }
}

# Resolve ${TELECOMPULSE_ROOT} into generated Kind config
$templateContent = Get-Content -Path $kindTemplatePath -Raw -Encoding UTF8
$resolvedContent = $templateContent.Replace('${TELECOMPULSE_ROOT}', $repoRootPosix)
Set-Content -Path $kindGeneratedPath -Value $resolvedContent -Encoding UTF8 -NoNewline

Write-Host "Configuration Kind générée : $kindGeneratedPath" -ForegroundColor Gray
Write-Host "  - $repoRootPosix/mlruns      -> /mnt/telecompulse/mlruns" -ForegroundColor Gray
Write-Host "  - $repoRootPosix/mlartifacts -> /mnt/telecompulse/mlartifacts" -ForegroundColor Gray
Write-Host "  - $repoRootPosix/data        -> /mnt/telecompulse/data" -ForegroundColor Gray

if ($GenerateConfigOnly) {
    Write-Host "Mode -GenerateConfigOnly : génération terminée sans déploiement." -ForegroundColor Yellow
    exit 0
}

# Ensure kind is discoverable in current shell PATH
if (-not (Get-Command kind -ErrorAction SilentlyContinue)) {
    $env:PATH = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
}

kubectl version --client >$null 2>&1
kind version >$null 2>&1
docker version >$null 2>&1

$clusters = kind get clusters
if ($clusters -notcontains $CLUSTER_NAME) {
    Write-Host "Creating Kind cluster '$CLUSTER_NAME'..." -ForegroundColor Yellow
    kind create cluster --name $CLUSTER_NAME --config $kindGeneratedPath
} else {
    Write-Host "Kind cluster '$CLUSTER_NAME' already exists." -ForegroundColor Green
}

Write-Host "Loading local Docker images into Kind..." -ForegroundColor Yellow
kind load docker-image telecompulse-api:latest --name $CLUSTER_NAME
kind load docker-image telecompulse-frontend:latest --name $CLUSTER_NAME

Write-Host "Applying Kubernetes manifests (Kustomize)..." -ForegroundColor Yellow
kubectl apply -k $k8sDir

if (Test-Path $secretsFilePath) {
    Write-Host "Applying local Kubernetes Secret from secrets.yaml..." -ForegroundColor Yellow
    kubectl apply -f $secretsFilePath
} else {
    Write-Host "Aucun secrets.yaml local détecté (Secret optionnel ignoré)." -ForegroundColor Gray
}

Write-Host "Waiting for deployments to be ready..." -ForegroundColor Yellow
kubectl wait --for=condition=available --timeout=300s deployment/telecompulse-api -n $NAMESPACE
kubectl wait --for=condition=available --timeout=300s deployment/telecompulse-frontend -n $NAMESPACE

Write-Host "=== Deployment complete! ===" -ForegroundColor Green
Write-Host "Frontend URL: http://localhost:30080" -ForegroundColor Cyan
Write-Host "Healthcheck:  http://localhost:30080/health" -ForegroundColor Gray
Write-Host "Swagger UI:   http://localhost:30080/docs" -ForegroundColor Gray
