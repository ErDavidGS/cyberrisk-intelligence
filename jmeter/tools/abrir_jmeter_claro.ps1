param([ValidateSet('radar','modulos','jdbc','audit')][string]$Tipo='radar')
$ErrorActionPreference='Stop'
$JmeterRoot=Split-Path $PSScriptRoot -Parent
$ProjectRoot=Split-Path $JmeterRoot -Parent
$Map=@{radar='03_Radar_Critico_N.jmx';modulos='02_Modulos_API.jmx';jdbc='01_PostgreSQL_JDBC.jmx';audit='04_Auditoria_Riesgo.jmx'}
$Jmeter = Join-Path $ProjectRoot 'herramientas-jmeter\apache-jmeter-5.6.3\bin\jmeter.bat'
if (-not (Test-Path -LiteralPath $Jmeter)) { throw 'Ejecuta primero jmeter\tools\instalar_jmeter.ps1' }
$Plan=Join-Path $JmeterRoot ('planes\'+$Map[$Tipo])
Write-Host 'Abriendo Apache JMeter con tema claro y el plan solicitado.'
Write-Host 'Las capturas deben corresponder a resultados reales; las cargas se ejecutan desde CLI.'
& $Jmeter '-Jjmeter.laf=javax.swing.plaf.metal.MetalLookAndFeel' '-t' $Plan
