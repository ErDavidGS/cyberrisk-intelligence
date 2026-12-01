param([string]$Version='5.6.3',[string]$JDBCVersion='42.7.14')
$ErrorActionPreference='Stop'
$JmeterRoot=Split-Path $PSScriptRoot -Parent
$ProjectRoot=Split-Path $JmeterRoot -Parent
$Dest=Join-Path $ProjectRoot 'herramientas-jmeter'
New-Item -ItemType Directory -Path $Dest -Force | Out-Null
& java -version
if ($LASTEXITCODE -ne 0) { throw 'Instala Java 17+ antes de ejecutar esta herramienta' }
$JmeterHome=Join-Path $Dest "apache-jmeter-$Version"
if (-not (Test-Path (Join-Path $JmeterHome 'bin\jmeter.bat'))) {
    $Source="https://downloads.apache.org/jmeter/binaries/apache-jmeter-$Version.zip"
    $Zip=Join-Path $Dest "apache-jmeter-$Version.zip"
    $Digest=Join-Path $Dest "apache-jmeter-$Version.zip.sha512"
    Write-Host "Descargando Apache JMeter desde $Source"
    try {
        Invoke-WebRequest -Uri $Source -OutFile $Zip -UseBasicParsing
        Invoke-WebRequest -Uri "$Source.sha512" -OutFile $Digest -UseBasicParsing
    } catch {
        throw "No se pudo descargar JMeter desde Apache. Puedes instalarlo manualmente desde https://jmeter.apache.org/download_jmeter.cgi : $_"
    }
    $Expected=([regex]::Match((Get-Content $Digest -Raw),'(?i)[0-9a-f]{128}')).Value.ToUpperInvariant()
    $Actual=(Get-FileHash $Zip -Algorithm SHA512).Hash.ToUpperInvariant()
    if (-not $Expected -or $Expected -ne $Actual) { throw 'La suma SHA512 del archivo de JMeter no coincide; no se extraerá.' }
    Expand-Archive -LiteralPath $Zip -DestinationPath $Dest -Force
}
$Driver=Join-Path $JmeterHome "lib\postgresql-$JDBCVersion.jar"
if (-not (Test-Path $Driver)) {
    $Source="https://jdbc.postgresql.org/download/postgresql-$JDBCVersion.jar"
    Write-Host "Descargando driver JDBC PostgreSQL desde $Source"
    Invoke-WebRequest -Uri $Source -OutFile $Driver -UseBasicParsing
}
$Bytes=[IO.File]::ReadAllBytes($Driver)
if ($Bytes.Length -lt 1024 -or $Bytes[0] -ne 80 -or $Bytes[1] -ne 75) { Remove-Item $Driver -ErrorAction SilentlyContinue; throw 'Driver JDBC invalido. Revise https://jdbc.postgresql.org/download/' }
Write-Host 'JMeter y controlador JDBC estan disponibles.' -ForegroundColor Green
Write-Host "Ruta: $JmeterHome"
Write-Host 'Abre JMeter con jmeter\tools\abrir_jmeter_claro.ps1'
