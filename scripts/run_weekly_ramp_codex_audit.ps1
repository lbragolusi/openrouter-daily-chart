param(
    [string]$CodexPath = "",
    [string]$PythonPath = ""
)

$ErrorActionPreference = "Stop"
$repoDirectory = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$collectorScript = Join-Path $repoDirectory "scripts\collect_ramp_audit_evidence.py"
$schemaPath = Join-Path $repoDirectory "config\ramp_audit_output_schema.json"
$auditDirectory = Join-Path $env:LOCALAPPDATA "OpenRouterDailyChart\RampAudit"
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$runLogPath = Join-Path $auditDirectory "codex-$timestamp.log"
$collectorErrorPath = Join-Path $auditDirectory "collector-$timestamp.err"
$resultTempPath = Join-Path $auditDirectory "result-$timestamp.tmp.json"
$lastResultPath = Join-Path $auditDirectory "last_result.json"

New-Item -ItemType Directory -Path $auditDirectory -Force | Out-Null

function Send-AuditNotification {
    param([string]$Message)
    $messageCommand = Join-Path $env:SystemRoot "System32\msg.exe"
    if (Test-Path -LiteralPath $messageCommand) {
        try {
            & $messageCommand $env:USERNAME $Message 2>$null | Out-Null
        } catch {
            # The log and non-zero task result remain available if no interactive
            # Windows session can receive the notification.
        }
    }
}

function Stop-AuditWithFailure {
    param([string]$Message)
    $failure = @{
        status = "fail"
        summary = $Message
        checked_at = (Get-Date).ToString("o")
        log = $runLogPath
    } | ConvertTo-Json
    Set-Content -LiteralPath $lastResultPath -Value $failure -Encoding UTF8
    Send-AuditNotification "Ramp weekly audit failed: $Message. See $lastResultPath"
    Write-Error $Message
    exit 1
}

if (-not (Test-Path -LiteralPath $collectorScript)) {
    Stop-AuditWithFailure "Evidence collector not found: $collectorScript"
}
if (-not (Test-Path -LiteralPath $schemaPath)) {
    Stop-AuditWithFailure "Audit output schema not found: $schemaPath"
}

if ([string]::IsNullOrWhiteSpace($PythonPath)) {
    $PythonPath = (& python -c "import sys; print(sys.executable)").Trim()
}
if (-not (Test-Path -LiteralPath $PythonPath)) {
    Stop-AuditWithFailure "Python executable not found: $PythonPath"
}

if ([string]::IsNullOrWhiteSpace($CodexPath)) {
    $codexCommand = Get-Command codex -ErrorAction SilentlyContinue
    if ($codexCommand) {
        $CodexPath = $codexCommand.Source
    } else {
        $candidate = Get-ChildItem -LiteralPath (Join-Path $env:USERPROFILE ".vscode\extensions") `
            -Filter "openai.chatgpt-*-win32-x64" -Directory -ErrorAction SilentlyContinue |
            Sort-Object LastWriteTime -Descending |
            ForEach-Object { Join-Path $_.FullName "bin\windows-x86_64\codex.exe" } |
            Where-Object { Test-Path -LiteralPath $_ } |
            Select-Object -First 1
        $CodexPath = $candidate
    }
}
if ([string]::IsNullOrWhiteSpace($CodexPath) -or -not (Test-Path -LiteralPath $CodexPath)) {
    Stop-AuditWithFailure "Codex CLI executable was not found."
}

$evidenceLines = & $PythonPath $collectorScript 2> $collectorErrorPath
$collectorExitCode = $LASTEXITCODE
$evidence = $evidenceLines -join [Environment]::NewLine
if ($collectorExitCode -ne 0 -or [string]::IsNullOrWhiteSpace($evidence)) {
    $collectorError = if (Test-Path -LiteralPath $collectorErrorPath) {
        (Get-Content -LiteralPath $collectorErrorPath -Raw).Trim()
    } else {
        "no collector diagnostics"
    }
    Stop-AuditWithFailure "Live Ramp evidence collection failed: $collectorError"
}

$prompt = @"
Act as a read-only weekly reliability auditor for the openrouter-daily-chart repository.
Do not edit files, commit, push, or change any external state.

Inspect generate_chart.py and compare its Ramp implementation with the live evidence below.
Use focused searches and targeted line ranges; do not dump the entire source file.
Return status=fail if any of these conditions holds:
- the code does not use Ramp's current /token-data endpoint;
- token spend or volume does not use maker-level rows exclusively, creating a double-count risk;
- the live maker-level token_spend and token_volume weeks differ from each other or from the latest complete week stated on Ramp's website;
- the latest complete all-token price date is older than the website's latest complete week;
- required OpenAI, Anthropic, or blend price series are missing;
- live maker rows or price rows are invalid, negative, or duplicated;
- the live endpoint is more than 28 days behind the collection date;
- the public report's Ramp dates differ from the current endpoint/website;
- the repository parser's validation logic no longer protects against endpoint, schema, dimension, date-alignment, or staleness regressions.

The legacy /chart-data endpoint may disappear without causing failure. A normal data-version or
date advance is not a failure. Base the decision on the evidence and repository code, not memory.
Keep findings concise. Return only the JSON object required by the supplied schema.

LIVE_EVIDENCE_JSON:
$evidence
"@

$previousErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = "Continue"
try {
    $prompt | & $CodexPath `
        -c 'approval_policy="never"' `
        -c 'model_reasoning_effort="medium"' `
        exec `
        --ephemeral `
        --sandbox read-only `
        --color never `
        -C $repoDirectory `
        --output-schema $schemaPath `
        --output-last-message $resultTempPath `
        - 2>&1 | Tee-Object -FilePath $runLogPath | Out-Null
    $codexExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $previousErrorActionPreference
}

if ($codexExitCode -ne 0) {
    Stop-AuditWithFailure "Codex harness exited with code $codexExitCode"
}
if (-not (Test-Path -LiteralPath $resultTempPath)) {
    Stop-AuditWithFailure "Codex harness produced no structured result"
}

try {
    $result = Get-Content -LiteralPath $resultTempPath -Raw | ConvertFrom-Json
} catch {
    Stop-AuditWithFailure "Codex harness produced invalid JSON"
}
Move-Item -LiteralPath $resultTempPath -Destination $lastResultPath -Force

if ($result.status -ne "pass") {
    $details = if ($result.findings) { $result.findings -join "; " } else { $result.summary }
    Send-AuditNotification "Ramp weekly audit found a mismatch: $details. See $lastResultPath"
    Write-Error "Ramp audit failed: $details"
    exit 1
}

Write-Output "Ramp weekly audit passed."
Write-Output "Website week: $($result.website_latest_week)"
Write-Output "Endpoint week: $($result.endpoint_latest_week)"
Write-Output "Endpoint prices: $($result.endpoint_latest_price_date)"
exit 0
