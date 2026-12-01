param(
    [ValidateRange(1,65535)][int]$FrontendPort = 5173,
    [ValidateRange(1,65535)][int]$BackendPort = 8000,
    [ValidateRange(1,65535)][int]$StreamlitPort = 8501,
    [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path $PSScriptRoot -Parent
$Runtime = Join-Path $Root '.runtime'
$State = Join-Path $Runtime 'services.json'
$Backend = Join-Path $Root 'backend'
$Frontend = Join-Path $Root 'frontend'
$Python = Join-Path $Backend '.venv\Scripts\python.exe'
$Node = (Get-Command node -ErrorAction Stop).Source
$Vite = Join-Path $Frontend 'node_modules\vite\bin\vite.js'
if (-not (Test-Path $Python) -or -not (Test-Path $Vite)) { throw 'Instala el proyecto con tools\setup_windows.ps1.' }
if (-not (Test-Path (Join-Path $Backend '.env')) -and -not $env:DATABASE_URL) { throw 'Falta backend\.env o DATABASE_URL.' }
if (@($FrontendPort,$BackendPort,$StreamlitPort | Sort-Object -Unique).Count -ne 3) { throw 'Los tres puertos deben ser distintos.' }
if (Test-Path $State) {
    $Managed = Get-Content -LiteralPath $State -Raw | ConvertFrom-Json
    foreach ($Entry in $Managed) {
        $Process = Get-Process -Id $Entry.pid -ErrorAction SilentlyContinue
        if ($Process -and $Process.StartTime.ToUniversalTime().Ticks.ToString() -eq $Entry.started) {
            throw "Ya hay un servicio del proyecto registrado en PID $($Entry.pid). Usa tools\verify_all.ps1 o tools\stop_all.ps1."
        }
    }
}

foreach ($Port in @($FrontendPort,$BackendPort,$StreamlitPort)) {
    $Listener = netstat -ano -p tcp | Select-String "^\s*TCP\s+\S+:$Port\s+\S+\s+LISTENING\s+(\d+)\s*$" | Select-Object -First 1
    if ($Listener) {
        $OwnerId = [int]$Listener.Matches[0].Groups[1].Value
        $Owner = Get-Process -Id $OwnerId -ErrorAction SilentlyContinue
        throw "Puerto $Port ocupado por $($Owner.ProcessName), PID $OwnerId. Selecciona otro puerto con los parametros de este script."
    }
}
Push-Location $Backend
try {
    & $Python -c "from sqlalchemy import text; from app.core import config; from app.core.database import engine; config.validate_production(); assert len(config.JWT_SECRET)>=32; assert engine.dialect.name=='postgresql'; connection=engine.connect(); assert connection.scalar(text('select 1')) == 1; connection.close()"
    if ($LASTEXITCODE -ne 0) { throw 'Revisa PostgreSQL, DATABASE_URL y JWT_SECRET.' }
    & $Python -m streamlit --version
    if ($LASTEXITCODE -ne 0) { throw 'Instala las dependencias de Streamlit con tools\setup_windows.ps1.' }
    & $Python -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo aplicar Alembic.' }
} finally { Pop-Location }

New-Item -ItemType Directory -Path $Runtime -Force | Out-Null
$Entries = [System.Collections.Generic.List[object]]::new()
function Start-ServiceProcess($Name, $Program, $Working, $Arguments, $Health) {
    $OutLog = Join-Path $Runtime "$Name.out.log"
    $ErrorLog = Join-Path $Runtime "$Name.err.log"
    $Child = Start-Process -FilePath $Program -WorkingDirectory $Working -ArgumentList $Arguments -PassThru -WindowStyle Hidden -RedirectStandardOutput $OutLog -RedirectStandardError $ErrorLog
    $Entries.Add(@{name=$Name;pid=$Child.Id;started=$Child.StartTime.ToUniversalTime().Ticks.ToString();health=$Health})
    ConvertTo-Json -InputObject @($Entries.ToArray()) | Set-Content -LiteralPath $State -Encoding UTF8
}

$PriorBackend = $env:CYBERRISK_BACKEND_LOCAL
$PriorApi = $env:CYBERRISK_API_URL
$PriorStreamlit = $env:VITE_STREAMLIT_URL
$PriorOrigin = $env:CYBERRISK_LOCAL_FRONTEND_ORIGIN
$BackendUrl = "http://127.0.0.1:$BackendPort"
$FrontendUrl = "http://127.0.0.1:$FrontendPort"
$StreamlitUrl = "http://127.0.0.1:$StreamlitPort"
try {
    $env:CYBERRISK_BACKEND_LOCAL = $BackendUrl
    $env:CYBERRISK_API_URL = $BackendUrl
    $env:VITE_STREAMLIT_URL = $StreamlitUrl
    $env:CYBERRISK_LOCAL_FRONTEND_ORIGIN = $FrontendUrl
    Start-ServiceProcess 'backend' $Python $Backend @('-m','uvicorn','app.main:app','--host','127.0.0.1','--port',"$BackendPort",'--no-access-log') "$BackendUrl/health"
    Start-ServiceProcess 'frontend' $Node $Frontend @('node_modules/vite/bin/vite.js','--host','127.0.0.1','--port',"$FrontendPort",'--strictPort','--configLoader','runner') $FrontendUrl
    Start-ServiceProcess 'streamlit' $Python $Root @('-m','streamlit','run','streamlit_app/app.py','--server.address','127.0.0.1','--server.port',"$StreamlitPort",'--server.headless','true','--browser.gatherUsageStats','false') "$StreamlitUrl/_stcore/health"
    & (Join-Path $PSScriptRoot 'verify_all.ps1') -WaitSeconds 75
} catch {
    if (Test-Path $State) { & (Join-Path $PSScriptRoot 'stop_all.ps1') }
    throw
} finally {
    $env:CYBERRISK_BACKEND_LOCAL = $PriorBackend
    $env:CYBERRISK_API_URL = $PriorApi
    $env:VITE_STREAMLIT_URL = $PriorStreamlit
    $env:CYBERRISK_LOCAL_FRONTEND_ORIGIN = $PriorOrigin
}
Write-Host "React $FrontendUrl | Swagger $BackendUrl/docs | Motor cientifico $StreamlitUrl" -ForegroundColor Green
if (-not $NoBrowser) {
    try { Start-Process -FilePath $FrontendUrl -ErrorAction Stop } catch { Write-Warning "Abre $FrontendUrl en el navegador." }
}
