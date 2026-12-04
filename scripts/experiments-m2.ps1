# M2 retrieval experiments on the dev split: chunker, embedding model, depth, candidate depth.
# Run from the repository root with Elasticsearch on localhost:9200 and Ollama on the host.
# Usage: $env:HANDBOOK_HARDWARE = "RTX 4070 12 GB"; scripts/experiments-m2.ps1
# Writes docs/results/data/m2-dev-<name>.json and .md for each run, then prints the comparisons.
# Stops on the first failing command.
$ErrorActionPreference = "Stop"

if (-not $env:HANDBOOK_HARDWARE) {
    [Console]::Error.WriteLine("Set HANDBOOK_HARDWARE to the machine description (for example 'RTX 4070 12 GB').")
    exit 1
}
if (-not ((Test-Path eval -PathType Container) -and (Test-Path data/collections -PathType Container))) {
    [Console]::Error.WriteLine("Run from the repository root.")
    exit 1
}

$env:LLM_PROVIDER = "openai_compat"
$env:PYTHONUTF8 = "1"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$Out = "docs/results/data"
New-Item -ItemType Directory -Force $Out | Out-Null

$Bge = "bge-m3:567m"
$Gemma = "embeddinggemma:300m"

function Invoke-Cli {
    # uv and the CLI write progress to stderr; Windows PowerShell 5.1 turns that into an error
    # record under "Stop". The exit code is the only failure test for a native command.
    $ErrorActionPreference = "Continue"
    uv run --project api handbook-rag @args
    $code = $LASTEXITCODE
    if ($code -ne 0) { throw "handbook-rag $($args -join ' ') exited with $code" }
}

function Invoke-Run([string]$Name, [string]$Embed, [string]$Chunker, [int]$Depth, [int]$CandidateDepth, [bool]$Ingest) {
    Write-Host "== ${Name}: embed=$Embed chunker=$Chunker depth=$Depth candidate_depth=$CandidateDepth"
    $env:EMBED_MODEL = $Embed
    $env:CANDIDATE_DEPTH = "$CandidateDepth"
    if ($Ingest) { Invoke-Cli ingest --lang tr --chunker $Chunker }
    Invoke-Cli eval retrieval --split dev --lang tr --chunker $Chunker --depth $Depth --out "$Out/m2-dev-$Name.json"
    $markdown = (Invoke-Cli eval report --in "$Out/m2-dev-$Name.json") -join "`n"
    # UTF-8 without a byte order mark and LF line ends, whatever the console codepage.
    $target = Join-Path (Get-Location) "$Out/m2-dev-$Name.md"
    [System.IO.File]::WriteAllText($target, $markdown + "`n", [System.Text.UTF8Encoding]::new($false))
}

Invoke-Run "bge-clause"      $Bge   "clause" 10 20 $true
Invoke-Run "bge-fixed"       $Bge   "fixed"  10 20 $true
Invoke-Run "gemma-clause"    $Gemma "clause" 10 20 $true
# The clause index for bge-m3 was built by the first run; the next runs only change query settings.
Invoke-Run "bge-clause-k3"   $Bge   "clause" 3  20 $false
Invoke-Run "bge-clause-k5"   $Bge   "clause" 5  20 $false
Invoke-Run "bge-clause-k8"   $Bge   "clause" 8  20 $false
Invoke-Run "bge-clause-cd10" $Bge   "clause" 10 10 $false
Invoke-Run "bge-clause-cd50" $Bge   "clause" 10 50 $false
# Confirmation runs on the chosen embedder: chunker and candidate depth with embeddinggemma.
Invoke-Run "gemma-fixed"       $Gemma "fixed"  10 20 $true
Invoke-Run "gemma-clause-cd10" $Gemma "clause" 10 10 $false
Invoke-Run "gemma-clause-cd50" $Gemma "clause" 10 50 $false

foreach ($other in "bge-fixed", "gemma-clause", "bge-clause-cd10", "bge-clause-cd50") {
    Write-Host ""
    Write-Host "### bge-clause (a) vs $other (b)"
    Invoke-Cli eval compare --a "$Out/m2-dev-bge-clause.json" --b "$Out/m2-dev-$other.json"
}

foreach ($other in "gemma-fixed", "gemma-clause-cd10", "gemma-clause-cd50") {
    Write-Host ""
    Write-Host "### gemma-clause (a) vs $other (b)"
    Invoke-Cli eval compare --a "$Out/m2-dev-gemma-clause.json" --b "$Out/m2-dev-$other.json"
}

# ---------------------------------------------------------------------------------------
# Test split, run once after the dev decisions. Commented out: the test set is frozen and a
# test run appends a line to eval/TEST_RUNS.md. These are the three runs exactly as run;
# they reuse the indexes built above. Uncomment only for a deliberate final run.
# ---------------------------------------------------------------------------------------
# function Invoke-TestRun([string]$Name, [string]$Embed, [string]$Chunker) {
#     Write-Host "== test ${Name}: embed=$Embed chunker=$Chunker depth=10 candidate_depth=20"
#     $env:EMBED_MODEL = $Embed
#     $env:CANDIDATE_DEPTH = "20"
#     Invoke-Cli eval retrieval --split test --final --lang tr --chunker $Chunker --depth 10 --out "$Out/m2-test-$Name.json"
#     $markdown = (Invoke-Cli eval report --in "$Out/m2-test-$Name.json") -join "`n"
#     $target = Join-Path (Get-Location) "$Out/m2-test-$Name.md"
#     [System.IO.File]::WriteAllText($target, $markdown + "`n", [System.Text.UTF8Encoding]::new($false))
# }
# Invoke-TestRun "gemma-clause" $Gemma "clause"
# Invoke-TestRun "gemma-fixed"  $Gemma "fixed"
# Invoke-TestRun "bge-clause"   $Bge   "clause"

# ---------------------------------------------------------------------------------------
# Cross-lingual runs: Turkish questions against the English index (bge-m3, clause chunker).
# Commented out: the controller runs these by hand. Only Clef questions whose gold clauses
# all exist in the English clause set are scored; the report records how many were skipped.
# ---------------------------------------------------------------------------------------
# $env:EMBED_MODEL = $Bge
# $env:CANDIDATE_DEPTH = "20"
# Invoke-Cli ingest --lang en --chunker clause
# Invoke-Cli eval retrieval --split dev --lang tr --index-lang en --chunker clause --depth 10 --out "$Out/m2-dev-xling.json"
# $markdown = (Invoke-Cli eval report --in "$Out/m2-dev-xling.json") -join "`n"
# [System.IO.File]::WriteAllText((Join-Path (Get-Location) "$Out/m2-dev-xling.md"), $markdown + "`n", [System.Text.UTF8Encoding]::new($false))
# # Test split: needs --final and appends a line to eval/TEST_RUNS.md.
# Invoke-Cli eval retrieval --split test --final --lang tr --index-lang en --chunker clause --depth 10 --out "$Out/m2-test-xling.json"
# $markdown = (Invoke-Cli eval report --in "$Out/m2-test-xling.json") -join "`n"
# [System.IO.File]::WriteAllText((Join-Path (Get-Location) "$Out/m2-test-xling.md"), $markdown + "`n", [System.Text.UTF8Encoding]::new($false))
