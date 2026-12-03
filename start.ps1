$ErrorActionPreference = "Stop"

$root = $PSScriptRoot
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "frontend"
$databasePath = (Join-Path $backend "paimana.db").Replace("\", "/")
$databaseUrl = "sqlite:///$databasePath"

function Test-ApiReady {
    try {
        $null = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2
        $spec = Invoke-WebRequest -Uri "http://127.0.0.1:8000/openapi.json" -TimeoutSec 3 -UseBasicParsing
        return $spec.Content.Contains("/api/v1/analytics/summary")
    }
    catch {
        return $false
    }
}

function Test-FrontendReady {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:5173" -TimeoutSec 2 -UseBasicParsing
        return $response.StatusCode -eq 200
    }
    catch {
        return $false
    }
}

function Start-DevTerminal {
    param(
        [string]$WorkingDirectory,
        [string]$Command
    )

    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($Command))
    Start-Process -FilePath "powershell.exe" `
        -WorkingDirectory $WorkingDirectory `
        -ArgumentList @("-NoExit", "-EncodedCommand", $encoded) | Out-Null
}

if (-not (Test-ApiReady)) {
    $apiCommand = "Set-Location -LiteralPath '$backend'; `$env:ENVIRONMENT='development'; `$env:DATABASE_URL='$databaseUrl'; python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
    Start-DevTerminal -WorkingDirectory $backend -Command $apiCommand

    $apiReady = $false
    for ($attempt = 0; $attempt -lt 20; $attempt++) {
        Start-Sleep -Seconds 1
        if (Test-ApiReady) {
            $apiReady = $true
            break
        }
    }
    if (-not $apiReady) {
        throw "The API did not become ready. Check the PAIMANA API terminal; port 8000 may already be in use."
    }
}

if (-not (Test-FrontendReady)) {
    $frontendCommand = "Set-Location -LiteralPath '$frontend'; `$env:VITE_API_URL='http://127.0.0.1:8000/api/v1'; npm run dev -- --host localhost"
    Start-DevTerminal -WorkingDirectory $frontend -Command $frontendCommand

    $frontendReady = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        Start-Sleep -Seconds 1
        if (Test-FrontendReady) {
            $frontendReady = $true
            break
        }
    }
    if (-not $frontendReady) {
        throw "The frontend did not become ready. Check the PAIMANA frontend terminal; port 5173 may already be in use."
    }
}

Write-Host "PAIMANA-AI is ready." -ForegroundColor Green
Write-Host "App: http://localhost:5173"
Write-Host "API docs: http://127.0.0.1:8000/docs"
Write-Host "Demo login: admin@paimana.ai / Admin@123"
