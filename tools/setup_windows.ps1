# Windows PowerShell 5+; run from the project root. Never overwrite an existing backend/.env.
$ErrorActionPreference='Stop'
$Root=Split-Path $PSScriptRoot -Parent
Set-Location $Root
Write-Host 'CyberRisk Intelligence | instalacion Windows' -ForegroundColor Cyan

$Existing=Test-Path 'backend\.env'
if (-not $Existing) {
    Write-Host 'Configuracion inicial de PostgreSQL (no se imprime la contraseña):'
    $DbHost=Read-Host 'Host PostgreSQL [127.0.0.1]'; if (-not $DbHost) { $DbHost='127.0.0.1' }
    $DbPort=Read-Host 'Puerto [5432]'; if (-not $DbPort) { $DbPort='5432' }
    $DbName=Read-Host 'Base de datos [cyberrisk]'; if (-not $DbName) { $DbName='cyberrisk' }
    $DbUser=Read-Host 'Usuario PostgreSQL [cyberrisk]'; if (-not $DbUser) { $DbUser='cyberrisk' }
    $SecureDbPass=Read-Host 'Contraseña PostgreSQL' -AsSecureString
    $PlainDbPass=[System.Net.NetworkCredential]::new('',$SecureDbPass).Password
    if (-not $PlainDbPass) { throw 'La contraseña no debe estar vacia' }
    $DbPassUrl=[Uri]::EscapeDataString($PlainDbPass)
    $DatabaseUrl="postgresql+psycopg://$($DbUser):$DbPassUrl@$($DbHost):$($DbPort)/$DbName"
    $AdminEmail=Read-Host 'Correo admin [admin@example.test]'; if (-not $AdminEmail) { $AdminEmail='admin@example.test' }
    & python -c 'import sys; assert sys.version_info[:2] == (3, 11)'
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 es obligatorio.' }
    & python -m venv backend\.venv
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear backend\.venv' }
    $Python='backend\.venv\Scripts\python.exe'
    & $Python -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { throw 'Fallo la actualizacion de pip' }
    & $Python -m pip install -r backend\requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Fallo la instalacion de las dependencias backend' }
    $JwtSecret=& $Python -c 'import secrets; print(secrets.token_urlsafe(48))'
    $AutomationSecret=& $Python -c 'import secrets; print(secrets.token_urlsafe(36))'
    $AdminPassword=& $Python -c 'import secrets; print(secrets.token_urlsafe(24))'
    # Avoid PowerShell's built-in $PWD (case-insensitive) automatic path variable.
    $EnvText=@"
APP_ENV=development
DATABASE_URL=$DatabaseUrl
JWT_SECRET=$JwtSecret
AUTOMATION_KEY=$AutomationSecret
SEED_ADMIN_EMAIL=$AdminEmail
SEED_ADMIN_PASSWORD=$AdminPassword
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
FRONTEND_URL=http://localhost:5173
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:3b
LANGFLOW_URL=http://localhost:7860
LANGFLOW_FLOW_ID=
LANGFLOW_API_KEY=
N8N_URL=http://localhost:5678
"@
    [IO.File]::WriteAllText((Join-Path $Root 'backend\.env'),$EnvText,(New-Object System.Text.UTF8Encoding($false)))
} else {
    Write-Host 'Se conserva backend\.env existente, contraseñas y secretos sin modificarlos.' -ForegroundColor Yellow
    $Python='backend\.venv\Scripts\python.exe'
    if (-not (Test-Path $Python)) {
        & python -c 'import sys; assert sys.version_info[:2] == (3, 11)'
        if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 es obligatorio.' }
        & python -m venv backend\.venv
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno virtual' }
    }
    & $Python -m pip install -r backend\requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Fallo pip en el backend' }
}
& $Python -m pip install --upgrade 'setuptools>=84.1.0'
if ($LASTEXITCODE -ne 0) { throw 'No se pudo actualizar setuptools' }
Push-Location backend
try {
    & '.\.venv\Scripts\python.exe' -m scripts.deploy
    if ($LASTEXITCODE -ne 0) { throw 'Fallo la inicializacion; revisa PostgreSQL, DATABASE_URL y los datos del administrador inicial.' }
} finally { Pop-Location }
& '.\backend\.venv\Scripts\python.exe' -m pip install -r streamlit_app\requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Fallo la instalacion de Streamlit' }
Push-Location frontend
try {
    npm.cmd ci
    if ($LASTEXITCODE -ne 0) { throw 'Fallo npm; comprueba Node y red' }
} finally { Pop-Location }
Write-Host 'Instalacion terminada.' -ForegroundColor Green
if (-not $Existing) {
    Write-Host ("Correo inicial: $AdminEmail")
    Write-Host ("Clave inicial: $AdminPassword")
    Write-Host 'Guarda esta clave localmente; cambia la clave tras entrar al sistema.'
} else { Write-Host 'La cuenta y clave iniciales permanecen como estaban.' }
Write-Host 'Plataforma: tools\start_all.ps1'
Write-Host 'JMeter: jmeter\tools\instalar_jmeter.ps1'
