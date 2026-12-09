param(
    [string]$TaskName = "Audit Ramp Data with Codex",
    [string]$WeeklyTime = "07:30"
)

$ErrorActionPreference = "Stop"
$repoDirectory = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$auditScript = Join-Path $repoDirectory "scripts\run_weekly_ramp_codex_audit.ps1"

if (-not (Test-Path -LiteralPath $auditScript)) {
    throw "Ramp audit launcher not found: $auditScript"
}
try {
    $scheduleTime = [datetime]::Today.Add(
        [TimeSpan]::ParseExact($WeeklyTime, "hh\:mm", $null)
    )
} catch {
    throw "WeeklyTime must use 24-hour HH:mm format, for example 07:30."
}

$powershellPath = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
$actionArguments = '-NoProfile -ExecutionPolicy Bypass -File "{0}"' -f $auditScript
$action = New-ScheduledTaskAction `
    -Execute $powershellPath `
    -Argument $actionArguments `
    -WorkingDirectory $repoDirectory
$trigger = New-ScheduledTaskTrigger `
    -Weekly `
    -WeeksInterval 1 `
    -DaysOfWeek Monday `
    -At $scheduleTime
$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Hours 1) `
    -MultipleInstances IgnoreNew

$userId = if ($env:USERDOMAIN) {
    "$env:USERDOMAIN\$env:USERNAME"
} else {
    $env:USERNAME
}
$principal = New-ScheduledTaskPrincipal `
    -UserId $userId `
    -LogonType Interactive `
    -RunLevel Limited

$task = New-ScheduledTask `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Principal $principal `
    -Description "Uses the local Codex harness to compare Ramp's live website, token-data endpoints, publisher implementation, and public report every Monday."

Register-ScheduledTask -TaskName $TaskName -InputObject $task -Force | Out-Null

$registered = Get-ScheduledTask -TaskName $TaskName
$info = Get-ScheduledTaskInfo -TaskName $TaskName
Write-Output "Weekly Ramp Codex audit task installed successfully."
Write-Output "Task: $($registered.TaskName)"
Write-Output "State: $($registered.State)"
Write-Output "Next run: $($info.NextRunTime)"
Write-Output "Start when available: $($registered.Settings.StartWhenAvailable)"
Write-Output "Run as: $userId (interactive logon)"
