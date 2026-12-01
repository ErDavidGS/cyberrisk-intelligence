param([ValidateRange(0,120)][int]$WaitSeconds = 0)
$ErrorActionPreference = 'Stop'
$State = Join-Path (Split-Path $PSScriptRoot -Parent) '.runtime\services.json'
if (-not (Test-Path $State)) { throw 'No hay servicios registrados. Ejecuta tools\start_all.ps1.' }
$Entries = Get-Content -LiteralPath $State -Raw | ConvertFrom-Json
$Deadline = (Get-Date).AddSeconds($WaitSeconds)
foreach ($Entry in $Entries) {
    $ready = $false
    do {
        $Child = Get-Process -Id $Entry.pid -ErrorAction SilentlyContinue
        if (-not $Child -or $Child.StartTime.ToUniversalTime().Ticks.ToString() -ne $Entry.started) {
            throw "$($Entry.name) termino. Revisa .runtime\$($Entry.name).err.log."
        }
        try {
            $Result = Invoke-WebRequest -Uri $Entry.health -UseBasicParsing -TimeoutSec 4
            $ready = $Result.StatusCode -eq 200
        } catch {
            if ((Get-Date) -lt $Deadline) { Start-Sleep -Seconds 1 }
        }
    } until ($ready -or (Get-Date) -ge $Deadline)
    if (-not $ready) { throw "$($Entry.name) no paso el health check. Revisa .runtime\$($Entry.name).err.log." }
    Write-Host "$($Entry.name) HTTP $($Result.StatusCode) $($Entry.health)" -ForegroundColor Green
}
