param(
    [ValidateSet('radar','modulos','jdbc','audit')][string]$Tipo='radar',
    [string]$Niveles='5,10,25,50,75,100,150,200,250,300,350,400,500',
    [ValidateRange(1,20)][int]$Repeticiones=3,
    [ValidateRange(20,600)][int]$DuracionSegundos=45,
    [ValidateRange(1,60)][int]$RampaSegundos=5,
    [ValidateRange(0,10000)][int]$PausaMilisegundos=150,
    [ValidateRange(0,50000)][int]$PausaEntreCorridasSegundos=5,
    [int]$MinRegistrosRadar=1,
    [string]$HostAPI='127.0.0.1',
    [int]$PuertoAPI=8000,
    [string]$HostDB='127.0.0.1',
    [int]$PuertoDB=5432,
    [string]$NombreDB='cyberrisk',
    [string]$UsuarioDB='cyberrisk',
    [int]$MaxPoolJDBC=20,
    [string]$EsquemaDB='public',
    [PSCredential]$Credencial,
    [switch]$SinRefinamiento
)
$ErrorActionPreference='Stop'
$ScriptRoot=$PSScriptRoot
$JmeterRoot=Split-Path $ScriptRoot -Parent
$ProjectRoot=Split-Path $JmeterRoot -Parent
$Map=@{radar='03_Radar_Critico_N.jmx';modulos='02_Modulos_API.jmx';jdbc='01_PostgreSQL_JDBC.jmx';audit='04_Auditoria_Riesgo.jmx'}
$Jmeter = Join-Path $ProjectRoot 'herramientas-jmeter\apache-jmeter-5.6.3\bin\jmeter.bat'
if (-not (Test-Path -LiteralPath $Jmeter)) { throw 'JMeter no instalado. Ejecuta jmeter\tools\instalar_jmeter.ps1' }
if ($EsquemaDB -notmatch '^[a-zA-Z_][a-zA-Z_0-9]*$') { throw 'Nombre de esquema PostgreSQL invalido.' }
$Plan=Join-Path $JmeterRoot ('planes\'+$Map[$Tipo])
$Nlist=@($Niveles.Split(',') | ForEach-Object { [int]$_.Trim() } | Sort-Object -Unique)
if ($Nlist.Count -eq 0 -or $Nlist[0] -lt 1) { throw 'La lista de N debe contener numeros positivos' }
$Stamp=Get-Date -Format 'yyyyMMdd_HHmmss'
$Folder=Join-Path $JmeterRoot "evidencias\$($Tipo)_$Stamp"
New-Item -ItemType Directory -Path $Folder -Force | Out-Null
$SecretProps=Join-Path $env:TEMP ("cyberrisk-jmeter-"+[Guid]::NewGuid().ToString('N')+'.properties')
$Esc={ param([string]$s) return (($s -replace '\\','\\') -replace '([:=])','\$1') }
$Token='';$TokenTime=[datetime]::MinValue
if ($Tipo -eq 'jdbc') {
    if ($Credencial) {
        $UsuarioDB=$Credencial.UserName
        $PasswordPlain=$Credencial.GetNetworkCredential().Password
    } else {
        $PasswordSecure=Read-Host -AsSecureString 'Contraseña del usuario PostgreSQL (no se almacenara en ZIP)'
        $PasswordPlain=[System.Net.NetworkCredential]::new('',$PasswordSecure).Password
    }
    $Common="jdbc_url=jdbc:postgresql://$($HostDB):$($PuertoDB)/$($NombreDB)?currentSchema=$EsquemaDB`njdbc_user=$UsuarioDB`njdbc_password=$(& $Esc $PasswordPlain)`njdbc_pool=$MaxPoolJDBC`n"
} else {
    if ($Credencial) {
        $Email=$Credencial.UserName
        $PasswordPlain=$Credencial.GetNetworkCredential().Password
    } else {
        $Email=Read-Host 'Correo de la cuenta para el escenario de carga [admin@example.test]'
        if (-not $Email) { $Email='admin@example.test' }
        $PasswordSecure=Read-Host -AsSecureString 'Contrasena de la cuenta (oculta)'
        $PasswordPlain=[System.Net.NetworkCredential]::new('',$PasswordSecure).Password
    }
    $BaseAPI="http://$($HostAPI):$PuertoAPI"
    try { $Check=Invoke-RestMethod -Uri ($BaseAPI+'/health') -TimeoutSec 10 } catch { throw "La API no responde en $BaseAPI : $_" }
    if ($Tipo -eq 'radar') {
        $body=@{email=$Email;password=$PasswordPlain}|ConvertTo-Json -Compress
        $login=Invoke-RestMethod -Method Post -Uri ($BaseAPI+'/api/v1/auth/login') -ContentType 'application/json' -Body $body
        $Token=$login.access_token;$TokenTime=Get-Date
        $Rows=Invoke-RestMethod -Headers @{Authorization="Bearer $Token"} -Uri ($BaseAPI+'/api/v1/radar?limit=200')
        if (@($Rows.items).Count -lt $MinRegistrosRadar) {
            throw "Radar tiene $(@($Rows.items).Count) asociaciones y MinRegistrosRadar=$MinRegistrosRadar. Registra CVE y vincula activos antes de probar N, o pasa -MinRegistrosRadar 0 para explorar sin datos."
        }
    }
    $Common="api_host=$HostAPI`napi_port=$PuertoAPI`napi_scheme=http`n"
}
Write-Host "Prueba: $Tipo | niveles: $Niveles | repeticiones: $Repeticiones | duracion: $DuracionSegundos segundos | rampa: $RampaSegundos segundos" -ForegroundColor Cyan
Write-Host 'IMPORTANTE: ejecutar en entorno autorizado; evitar pruebas contra CISA o FIRST. No usar modo grafico para generar carga.'
try {
    foreach ($N in $Nlist) {
        for ($Rep=1; $Rep -le $Repeticiones; $Rep++) {
            if ($Tipo -ne 'jdbc' -and (($Token -eq '') -or ((Get-Date)-$TokenTime).TotalMinutes -gt 15)) {
                $body=@{email=$Email;password=$PasswordPlain}|ConvertTo-Json -Compress
                $login=Invoke-RestMethod -Method Post -Uri ($BaseAPI+'/api/v1/auth/login') -ContentType 'application/json' -Body $body
                $Token=$login.access_token;$TokenTime=Get-Date
            }
            $Properties=$Common+"auth_token=$(& $Esc $Token)`n"
            [System.IO.File]::WriteAllText($SecretProps,$Properties,(New-Object System.Text.UTF8Encoding $false))
            $JTL=Join-Path $Folder ("N$($N)_R$($Rep).jtl")
            $Log=Join-Path $Folder ("N$($N)_R$($Rep).log")
            $Ramp=$RampaSegundos
            Write-Host "Ejecutando N=$N, repeticion=$Rep/$Repeticiones" -ForegroundColor Cyan
            & $Jmeter '-n' '-t' $Plan '-q' $SecretProps "-Jthreads=$N" "-Jduration_sec=$DuracionSegundos" "-Jramp_sec=$Ramp" "-Jthink_ms=$PausaMilisegundos" '-Jjmeter.save.saveservice.output_format=csv' '-Jjmeter.save.saveservice.thread_counts=true' '-Jjmeter.save.saveservice.timestamp_format=ms' '-l' $JTL '-j' $Log
            if ($LASTEXITCODE -ne 0) { Write-Warning "JMeter salio con codigo $LASTEXITCODE para N=$N; revisar JTL y LOG." }
            if (-not (Test-Path $JTL)) { throw "JMeter no genero $JTL. Revise el log $Log" }
            Start-Sleep -Seconds $PausaEntreCorridasSegundos
        }
        & python (Join-Path $ScriptRoot 'analizar_resultados.py') --directorio $Folder --duracion $DuracionSegundos --repeticiones $Repeticiones --modo $Tipo
        if ($LASTEXITCODE -ne 0) { throw 'El analizador de resultados ha fallado' }
        $State=Get-Content (Join-Path $Folder 'resultados_N.json') -Raw | ConvertFrom-Json
        # Stop at first failed / incomplete level. This creates the needed adjacent boundary.
        $Last=($State.niveles | Where-Object { $_.N -eq $N } | Select-Object -First 1)
        if ($Last -and (-not $Last.cero_errores_todas)) {
            Write-Warning "Nivel N=$N NO cumple 0 % de error en las repeticiones; fin de escalera."
            break
        }
    }
    # Optional binary refinement after a 0%-error level and the first failing level.
    # Each intermediate N is measured with the same repetitions and saved as authentic JTL.
    if ($Tipo -eq 'radar' -and -not $SinRefinamiento) {
        $State=Get-Content (Join-Path $Folder 'resultados_N.json') -Raw | ConvertFrom-Json
        $Lower=$State.N_confirmado
        $Upper=$State.primer_nivel_no_conforme
        while ($null -ne $Lower -and $null -ne $Upper -and ($Upper - $Lower) -gt 1) {
            $Mid=[int][math]::Floor(($Upper + $Lower)/2)
            Write-Host "REFINAMIENTO INTERMEDIO N=$Mid (intervalo $Lower a $Upper)" -ForegroundColor Cyan
            for ($Rep=1; $Rep -le $Repeticiones; $Rep++) {
                if (($Token -eq '') -or ((Get-Date)-$TokenTime).TotalMinutes -gt 15) {
                    $body=@{email=$Email;password=$PasswordPlain}|ConvertTo-Json -Compress
                    $login=Invoke-RestMethod -Method Post -Uri ($BaseAPI+'/api/v1/auth/login') -ContentType 'application/json' -Body $body
                    $Token=$login.access_token;$TokenTime=Get-Date
                }
                $Properties=$Common+"auth_token=$(& $Esc $Token)`n"
                [System.IO.File]::WriteAllText($SecretProps,$Properties,(New-Object System.Text.UTF8Encoding $false))
                $JTL=Join-Path $Folder ("N$($Mid)_R$($Rep).jtl")
                $Log=Join-Path $Folder ("N$($Mid)_R$($Rep).log")
                & $Jmeter '-n' '-t' $Plan '-q' $SecretProps "-Jthreads=$Mid" "-Jduration_sec=$DuracionSegundos" "-Jramp_sec=$RampaSegundos" "-Jthink_ms=$PausaMilisegundos" '-Jjmeter.save.saveservice.output_format=csv' '-Jjmeter.save.saveservice.thread_counts=true' '-Jjmeter.save.saveservice.timestamp_format=ms' '-l' $JTL '-j' $Log
                if (-not (Test-Path $JTL)) { throw "No existe el resultado JTL para N=$Mid. Revisa $Log" }
                Start-Sleep -Seconds $PausaEntreCorridasSegundos
            }
            & python (Join-Path $ScriptRoot 'analizar_resultados.py') --directorio $Folder --duracion $DuracionSegundos --repeticiones $Repeticiones --modo $Tipo
            if ($LASTEXITCODE -ne 0) { throw 'Fallo analizador en refinamiento' }
            $State=Get-Content (Join-Path $Folder 'resultados_N.json') -Raw | ConvertFrom-Json
            $MidResult=$State.niveles | Where-Object { $_.N -eq $Mid } | Select-Object -First 1
            if ($MidResult.cero_errores_todas) { $Lower=$Mid } else { $Upper=$Mid }
        }
        Write-Host "Intervalo final medido: N conforme=$Lower y nivel siguiente no conforme=$Upper" -ForegroundColor Green
    }
    Write-Host "Archivos de resultados reales: $Folder" -ForegroundColor Green
    Write-Host ("Abre: "+(Join-Path $Folder 'informe_blanco.html'))
} finally {
    Remove-Item $SecretProps -Force -ErrorAction SilentlyContinue
}
