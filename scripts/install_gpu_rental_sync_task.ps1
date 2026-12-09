param(
    [string]$TaskName = "Publish GPU Rental Prices",
    [string]$DailyTime = "07:00",
    [string]$WorkbookPath = (Join-Path $env:USERPROFILE "Tenax Capital Ltd\S Drive Site - Documents\Analysis\Reports\Semiconductors\GPU Rental Prices.xlsm")
)

$ErrorActionPreference = "Stop"
$repoDirectory = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$syncScript = Join-Path $repoDirectory "scripts\sync_gpu_rental_data.py"

if (-not (Test-Path -LiteralPath $syncScript)) {
    throw "GPU sync script not found: $syncScript"
}
if (-not (Test-Path -LiteralPath $WorkbookPath)) {
    throw "GPU rental workbook not found: $WorkbookPath"
}

try {
    $scheduleTime = [datetime]::Today.Add([TimeSpan]::ParseExact($DailyTime, "hh\:mm", $null))
} catch {
    throw "DailyTime must use 24-hour HH:mm format, for example 07:00."
}

$pythonPath = (& python -c "import sys; print(sys.executable)").Trim()
if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw "Python executable not found: $pythonPath"
}
$actionArguments = '"{0}" --workbook "{1}" --push' -f $syncScript, $WorkbookPath
$action = New-ScheduledTaskAction `
    -Execute $pythonPath `
    -Argument $actionArguments `
    -WorkingDirectory $repoDirectory
$trigger = New-ScheduledTaskTrigger -Daily -At $scheduleTime
$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 30) `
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
    -Description "Extracts current GPU rental prices from the synced SharePoint workbook, commits the CSV, and triggers the GitHub Pages publish."

Register-ScheduledTask -TaskName $TaskName -InputObject $task -Force | Out-Null

$registered = Get-ScheduledTask -TaskName $TaskName
$info = Get-ScheduledTaskInfo -TaskName $TaskName
Write-Output "GPU rental-price sync task installed successfully."
Write-Output "Task: $($registered.TaskName)"
Write-Output "State: $($registered.State)"
Write-Output "Next run: $($info.NextRunTime)"
Write-Output "Workbook: $WorkbookPath"
Write-Output "Run as: $userId (interactive logon)"
