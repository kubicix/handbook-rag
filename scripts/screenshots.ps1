# Capture the README screenshots with Playwright against the live stack (real model, not the stub).
# Starts nothing: bring the stack up and ingest first. Checks that the API answers ready and that a
# sample answer comes from a model other than "stub", then runs web/e2e/screenshots.spec.ts.
# Usage: scripts/screenshots.ps1 [base-url]   (default http://localhost:8080, the web container)
param([string]$BaseUrl = "http://localhost:8080")

$ErrorActionPreference = "Stop"
$AskTimeoutS = 240

function Stop-Screenshots([string]$Message) {
    [Console]::Error.WriteLine("SCREENSHOTS FAILED: $Message")
    exit 1
}

Write-Host "Checking $BaseUrl/api/health/ready"
try {
    $null = Invoke-RestMethod -Uri "$BaseUrl/api/health/ready" -TimeoutSec 10
} catch {
    Stop-Screenshots "the API was not ready at $BaseUrl (start the stack and ingest first): $($_.Exception.Message)"
}

Write-Host "Checking that the model is not the stub (one sample question, up to ${AskTimeoutS}s)"
$payload = @{ collection_id = "ornek-sirket"; question = "Maa$([char]0x015F) bordromu nereden indirebilirim?" } |
    ConvertTo-Json -Compress
$bytes = [System.Text.Encoding]::UTF8.GetBytes($payload)
try {
    $response = Invoke-RestMethod -Method Post -Uri "$BaseUrl/api/ask" `
        -ContentType "application/json; charset=utf-8" -Body $bytes -TimeoutSec $AskTimeoutS
} catch {
    Stop-Screenshots "POST /api/ask failed: $($_.Exception.Message)"
}
if (-not $response.model) { Stop-Screenshots "the answer carried no model name" }
if ($response.model -eq "stub") {
    Stop-Screenshots "the stack runs the stub model; start it with LLM_PROVIDER=openai_compat"
}
Write-Host "Model: $($response.model)"

Write-Host "Running the screenshot spec"
Push-Location (Join-Path $PSScriptRoot "..\web")
$previousLive = $env:E2E_LIVE
$previousBaseUrl = $env:E2E_BASE_URL
try {
    $env:E2E_LIVE = "1"
    $env:E2E_BASE_URL = $BaseUrl
    npx playwright test e2e/screenshots.spec.ts
    if ($LASTEXITCODE -ne 0) { Stop-Screenshots "the screenshot spec failed (exit code $LASTEXITCODE)" }
} finally {
    $env:E2E_LIVE = $previousLive
    $env:E2E_BASE_URL = $previousBaseUrl
    Pop-Location
}
Write-Host "SCREENSHOTS OK: see docs/img/"
