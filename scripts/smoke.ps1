# Smoke test: wait for the API to be live, ingest the sample collection, require ready, ask one
# question. Ready needs the index, so it is checked only after ingest.
# Usage: scripts/smoke.ps1 [base-url]   (default http://localhost:8000)
param([string]$BaseUrl = "http://localhost:8000")

$ErrorActionPreference = "Stop"
$ReadyTimeoutS = 120
$AskTimeoutS = 180

function Stop-Smoke([string]$Message) {
    [Console]::Error.WriteLine("SMOKE FAILED: $Message")
    exit 1
}

Write-Host "Waiting for $BaseUrl/api/health/live (up to ${ReadyTimeoutS}s)"
$deadline = (Get-Date).AddSeconds($ReadyTimeoutS)
$live = $false
while (-not $live) {
    try {
        $null = Invoke-RestMethod -Uri "$BaseUrl/api/health/live" -TimeoutSec 5
        $live = $true
    } catch {
        if ((Get-Date) -gt $deadline) { Stop-Smoke "the API was not live after ${ReadyTimeoutS}s" }
        Start-Sleep -Seconds 2
    }
}

Write-Host "Ingesting the sample collection"
docker compose exec -T api handbook-rag ingest --lang tr --chunker fixed
if ($LASTEXITCODE -ne 0) { Stop-Smoke "ingest returned exit code $LASTEXITCODE" }

Write-Host "Checking $BaseUrl/api/health/ready"
try {
    $null = Invoke-RestMethod -Uri "$BaseUrl/api/health/ready" -TimeoutSec 10
} catch {
    Stop-Smoke "the API was not ready after ingest: $($_.Exception.Message)"
}

Write-Host "Asking the sample question"
$payload = @{ collection_id = "ornek-sirket"; question = "Maa$([char]0x015F) bordromu nereden indirebilirim?" } |
    ConvertTo-Json -Compress
$bytes = [System.Text.Encoding]::UTF8.GetBytes($payload)
try {
    $response = Invoke-RestMethod -Method Post -Uri "$BaseUrl/api/ask" `
        -ContentType "application/json; charset=utf-8" -Body $bytes -TimeoutSec $AskTimeoutS
} catch {
    Stop-Smoke "POST /api/ask failed: $($_.Exception.Message)"
}

$first = $null
if ($response.citations -and @($response.citations).Count -gt 0) { $first = @($response.citations)[0].clause_id }
if ($response.kind -ne "answer" -or $first -ne "bordro/erisim") {
    Stop-Smoke "expected kind=answer and first citation bordro/erisim, got kind=$($response.kind) first citation=$first"
}
Write-Host "SMOKE OK: kind=answer cited=bordro/erisim model=$($response.model)"
