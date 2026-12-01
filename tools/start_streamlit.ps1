param([ValidateRange(1,65535)][int]$Port = 8501)
$ErrorActionPreference = 'Stop'
$Root = Split-Path $PSScriptRoot -Parent
$previousApi = $env:CYBERRISK_API_URL
if (-not $previousApi) { $env:CYBERRISK_API_URL = 'http://127.0.0.1:8000' }
Push-Location $Root
try {
    & '.\backend\.venv\Scripts\python.exe' -m streamlit run streamlit_app/app.py --server.address 127.0.0.1 --server.port $Port --server.headless true --browser.gatherUsageStats false
    if ($LASTEXITCODE -ne 0) { throw "Streamlit salio con codigo $LASTEXITCODE" }
} finally {
    $env:CYBERRISK_API_URL = $previousApi
    Pop-Location
}
