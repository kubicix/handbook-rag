# Clean-clone reproduction: start the Compose stack, ingest the Turkish corpus, run the dev retrieval
# and answer evaluations, render both reports and print the two summary tables.
# Run from the repository root.
# Usage: scripts/reproduce.ps1 [live|stub]   (default: live)
#   live  needs Docker, uv and Ollama on the host with EMBED_MODEL and LLM_MODEL pulled (defaults
#         bge-m3:567m and gemma4:12b). Writes eval/runs/reproduce-*.json and .md (git-ignored).
#   stub  needs Docker. Starts the stack with scripted answers and runs scripts/smoke.ps1.
#         The evaluation CLI refuses stub mode (stub embeddings are trigram hashes, not meaning),
#         so no table is produced. If uv is on the host, the script checks that the refusal
#         happens; without uv it skips that check.
# Optional: $env:HANDBOOK_HARDWARE = "<machine description>" is recorded in the results files.
# The test split and --final are never used.
param([ValidateSet("live", "stub")][string]$Mode = "live")

$ErrorActionPreference = "Stop"

function Stop-Reproduce([string]$Message) {
    [Console]::Error.WriteLine("REPRODUCE FAILED: $Message")
    exit 1
}

if (-not ((Test-Path eval -PathType Container) -and (Test-Path data/collections -PathType Container) -and (Test-Path compose.yaml))) {
    Stop-Reproduce "run from the repository root."
}

$BaseUrl = "http://localhost:8000"
$OllamaUrl = "http://localhost:11434"
$EmbedModel = if ($env:EMBED_MODEL) { $env:EMBED_MODEL } else { "bge-m3:567m" }
$LlmModel = if ($env:LLM_MODEL) { $env:LLM_MODEL } else { "gemma4:12b" }
$Runs = "eval/runs"
$RetrievalJson = "$Runs/reproduce-retrieval-dev.json"
$AnswersJson = "$Runs/reproduce-answers-dev.json"
$LiveTimeoutS = 180
$WarmupTimeoutS = 300

# Runs a native command, echoing it first; any non-zero exit code stops the script.
function Invoke-Step {
    Write-Host ("+ " + ($args -join " "))
    $exe = $args[0]
    $rest = @($args | Select-Object -Skip 1)
    & $exe @rest
    if ($LASTEXITCODE -ne 0) { Stop-Reproduce "'$($args -join ' ')' exited with code $LASTEXITCODE" }
}

# Posts one JSON body to the model endpoint on the host (warm-up, trap 16: the first request after
# a model load can exceed the normal timeout).
function Send-Warmup([string]$Name, [string]$Path, [string]$Body) {
    Write-Host "+ warm-up ${Name}: POST $OllamaUrl$Path"
    try {
        $null = Invoke-RestMethod -Method Post -Uri "$OllamaUrl$Path" -ContentType "application/json" `
            -Body ([System.Text.Encoding]::UTF8.GetBytes($Body)) -TimeoutSec $WarmupTimeoutS
    } catch {
        Stop-Reproduce "warm-up request for $Name failed: $($_.Exception.Message)"
    }
}

# Prints the "All questions" section of a rendered report.
function Write-Summary([string]$Path) {
    $on = $false
    foreach ($line in [System.IO.File]::ReadAllLines((Resolve-Path $Path).Path, [System.Text.Encoding]::UTF8)) {
        if ($line -like "## All questions*") { $on = $true; Write-Host $line; continue }
        if ($line -like "## *") { $on = $false }
        if ($on) { Write-Host $line }
    }
}

# Environment variables this script sets are restored when it ends, so the caller's shell is unchanged.
$touched = "LLM_PROVIDER", "K_CONTEXT", "CANDIDATE_DEPTH", "RETRIEVAL_METHOD", "RETRIEVAL_METHOD_EN", "CHUNKER", "VERSION_TRIGGER_RANK",
    "LLM_REASONING_EFFORT", "EMBED_MODEL", "LLM_MODEL", "PYTHONUTF8", "ES_URL", "LLM_BASE_URL", "EMBED_BASE_URL"
$saved = @{}
foreach ($name in $touched) { $saved[$name] = [Environment]::GetEnvironmentVariable($name) }
$savedEncoding = [Console]::OutputEncoding

try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8

    # Settings of the published configuration, set explicitly so an edited .env cannot change them.
    if ($Mode -eq "live") {
        $env:LLM_PROVIDER = "openai_compat"; $env:K_CONTEXT = "5"; $env:CANDIDATE_DEPTH = "20"; $env:RETRIEVAL_METHOD = "hybrid"; $env:RETRIEVAL_METHOD_EN = "dense"
    } else {
        $env:LLM_PROVIDER = "stub"; $env:K_CONTEXT = "400"; $env:CANDIDATE_DEPTH = "400"; $env:RETRIEVAL_METHOD = "bm25"
    }
    $env:CHUNKER = "fixed"; $env:VERSION_TRIGGER_RANK = "2"; $env:LLM_REASONING_EFFORT = "none"
    $env:EMBED_MODEL = $EmbedModel; $env:LLM_MODEL = $LlmModel; $env:PYTHONUTF8 = "1"

    if ($Mode -eq "live") {
        Write-Host "== Checking the models at $OllamaUrl"
        try {
            $tags = Invoke-RestMethod -Uri "$OllamaUrl/api/tags" -TimeoutSec 10
        } catch {
            Stop-Reproduce "no model endpoint at $OllamaUrl (is Ollama running on the host?)"
        }
        $names = @($tags.models | ForEach-Object { $_.name })
        foreach ($model in @($EmbedModel, $LlmModel)) {
            if ($names -notcontains $model) { Stop-Reproduce "model $model is not present at $OllamaUrl; run: ollama pull $model" }
            Write-Host "found $model"
        }
    }

    Write-Host "== Starting the stack ($Mode mode)"
    # Ollama runs on the host; the api container reaches it through host.docker.internal.
    # Every service is recreated so the api container takes the settings above and nginx in web
    # re-resolves api (a stale web container answers 502).
    $env:LLM_BASE_URL = "http://host.docker.internal:11434/v1"
    Invoke-Step docker compose --profile app up -d --build --force-recreate

    Write-Host "== Waiting for $BaseUrl/api/health/live (up to ${LiveTimeoutS}s)"
    $deadline = (Get-Date).AddSeconds($LiveTimeoutS)
    $live = $false
    while (-not $live) {
        try {
            $null = Invoke-RestMethod -Uri "$BaseUrl/api/health/live" -TimeoutSec 5
            $live = $true
        } catch {
            if ((Get-Date) -gt $deadline) { Stop-Reproduce "the API was not live after ${LiveTimeoutS}s" }
            Start-Sleep -Seconds 2
        }
    }

    if ($Mode -eq "stub") {
        Write-Host "== Smoke check against the stub stack (waits, ingests, checks ready, asks one question)"
        Write-Host "+ scripts/smoke.ps1 $BaseUrl"
        & (Join-Path $PSScriptRoot "smoke.ps1") $BaseUrl
        if ($LASTEXITCODE -ne 0) { Stop-Reproduce "the smoke check failed" }
        Write-Host "== Checking that the evaluation CLI refuses stub mode"
        if (Get-Command uv -ErrorAction SilentlyContinue) {
            Write-Host "+ uv run --project api handbook-rag eval retrieval --split dev --out $RetrievalJson"
            $ErrorActionPreference = "Continue"
            $refusal = & uv run --project api handbook-rag eval retrieval --split dev --out $RetrievalJson 2>&1
            $code = $LASTEXITCODE
            $ErrorActionPreference = "Stop"
            $refusalText = ($refusal | ForEach-Object { "$_" }) -join "`n"
            Write-Host $refusalText
            if ($code -ne 2) { Stop-Reproduce "expected exit code 2 from eval retrieval in stub mode, got $code" }
            if (-not $refusalText.Contains("stub mode cannot measure")) {
                Stop-Reproduce "eval retrieval exited with code 2 but did not print the stub-mode refusal"
            }
        } else {
            Write-Host "skipped: uv not found"
        }
        Write-Host "REPRODUCE OK (stub: stack, ingest and smoke passed; no evaluation tables in stub mode)"
        return
    }

    # Warm each model right before its first use: Ollama unloads an idle model after 5 minutes.
    Send-Warmup "embedding" "/v1/embeddings" "{`"model`":`"$EmbedModel`",`"input`":`"warm-up`"}"
    Write-Host "== Ingesting the Turkish corpus (fixed chunker)"
    Invoke-Step docker compose exec -T api handbook-rag ingest --lang tr --chunker fixed
    Write-Host "+ GET $BaseUrl/api/health/ready"
    try {
        $null = Invoke-RestMethod -Uri "$BaseUrl/api/health/ready" -TimeoutSec 10
    } catch {
        Stop-Reproduce "the API was not ready after ingest: $($_.Exception.Message)"
    }

    # The evaluation runs on the host, as the M2 and M3 runs did: Elasticsearch on localhost:9200
    # (published by Compose) and Ollama on localhost:11434.
    $env:ES_URL = "http://localhost:9200"; $env:LLM_BASE_URL = "$OllamaUrl/v1"; $env:EMBED_BASE_URL = "$OllamaUrl/v1"

    $null = New-Item -ItemType Directory -Force -Path $Runs
    Write-Host "== Retrieval evaluation, dev split"
    Invoke-Step uv run --project api handbook-rag eval retrieval --split dev --lang tr --chunker fixed --depth 10 --out $RetrievalJson
    Send-Warmup "generation" "/v1/chat/completions" `
        "{`"model`":`"$LlmModel`",`"messages`":[{`"role`":`"user`",`"content`":`"ok`"}],`"max_tokens`":8,`"reasoning_effort`":`"none`"}"
    Write-Host "== Answer evaluation, dev split, one repeat"
    Invoke-Step uv run --project api handbook-rag eval answers --split dev --repeats 1 --out $AnswersJson

    Write-Host "== Rendering the reports"
    foreach ($json in @($RetrievalJson, $AnswersJson)) {
        $md = [System.IO.Path]::ChangeExtension($json, ".md")
        Write-Host "+ uv run --project api handbook-rag eval report --in $json > $md"
        $text = & uv run --project api handbook-rag eval report --in $json
        if ($LASTEXITCODE -ne 0) { Stop-Reproduce "eval report for $json exited with code $LASTEXITCODE" }
        # UTF-8 without BOM and LF line endings, like the files the .sh twin writes.
        $full = Join-Path (Get-Location).Path $md
        [System.IO.File]::WriteAllText($full, (($text -join "`n") + "`n"), (New-Object System.Text.UTF8Encoding($false)))
    }

    Write-Host ""
    Write-Host "== Summary: retrieval, dev ($Runs/reproduce-retrieval-dev.md)"
    Write-Summary ([System.IO.Path]::ChangeExtension($RetrievalJson, ".md"))
    Write-Host "== Summary: answers, dev, repeat 1 ($Runs/reproduce-answers-dev.md)"
    Write-Summary ([System.IO.Path]::ChangeExtension($AnswersJson, ".md"))
    Write-Host "REPRODUCE OK"
} finally {
    foreach ($name in $touched) { [Environment]::SetEnvironmentVariable($name, $saved[$name]) }
    [Console]::OutputEncoding = $savedEncoding
}
