param([ValidateRange(1,65535)][int]$Port = 5173)
$ErrorActionPreference = 'Stop'
Push-Location (Join-Path (Split-Path $PSScriptRoot -Parent) 'frontend')
try {
    npm.cmd run dev -- --port $Port --strictPort
    if ($LASTEXITCODE -ne 0) { throw "Vite salio con codigo $LASTEXITCODE" }
} finally { Pop-Location }
