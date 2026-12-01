$ErrorActionPreference = 'Stop'
$State = Join-Path (Split-Path $PSScriptRoot -Parent) '.runtime\services.json'
if (-not (Test-Path $State)) { return }
$Entries = Get-Content -LiteralPath $State -Raw | ConvertFrom-Json
foreach ($Entry in $Entries) {
    $Child = Get-Process -Id $Entry.pid -ErrorAction SilentlyContinue
    if ($Child -and $Child.StartTime.ToUniversalTime().Ticks.ToString() -eq $Entry.started) {
        & taskkill.exe /PID $Child.Id /T /F | Out-Null
        if ($LASTEXITCODE -ne 0 -and (Get-Process -Id $Child.Id -ErrorAction SilentlyContinue)) {
            throw "No se pudo detener $($Entry.name) PID $($Child.Id)."
        }
        Write-Host "Detenido $($Entry.name) PID $($Entry.pid)."
    }
}
Remove-Item -LiteralPath $State
