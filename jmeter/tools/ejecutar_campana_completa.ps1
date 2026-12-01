$ErrorActionPreference='Stop'
$Root=Split-Path $PSScriptRoot -Parent
Write-Host 'FASE 1 - BD: JDBC y PostgreSQL. No afectara datos: consultas SELECT.'
& (Join-Path $PSScriptRoot 'ejecutar_escalones.ps1') -Tipo jdbc -Niveles '5,10,25,50' -Repeticiones 3 -DuracionSegundos 45 -RampaSegundos 5
Write-Host 'FASE 2 - Modulos API (10 endpoints autorizados)'
& (Join-Path $PSScriptRoot 'ejecutar_escalones.ps1') -Tipo modulos -Niveles '5,10,25,50' -Repeticiones 3 -DuracionSegundos 45 -RampaSegundos 5
Write-Host 'FASE 3 - Encontrar N del RADAR CRITICO'
& (Join-Path $PSScriptRoot 'ejecutar_escalones.ps1') -Tipo radar -Niveles '5,10,25,50,75,100,150,200,250,300,350,400,500' -Repeticiones 3 -DuracionSegundos 45 -RampaSegundos 5
Write-Host 'Listo. Las evidencias reales estan en jmeter\evidencias\; adjuntar capturas en fondo claro.'
