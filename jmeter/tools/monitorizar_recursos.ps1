param([ValidateRange(1,60)][int]$CadaSegundos=5,[ValidateRange(1,36000)][int]$DuracionSegundos=600)
$ErrorActionPreference='Stop'
$Root=Split-Path $PSScriptRoot -Parent
$Output=Join-Path $Root ('evidencias\recursos_'+(Get-Date -Format 'yyyyMMdd_HHmmss')+'.csv')
$Records=New-Object System.Collections.Generic.List[object]
Write-Host 'Monitor local activo. Inicia JMeter en otra terminal. Guardando valores observados de CPU, RAM y procesos.'
$Stop=(Get-Date).AddSeconds($DuracionSegundos)
while ((Get-Date) -lt $Stop) {
    try {
        $Cpu=Get-CimInstance Win32_Processor -ErrorAction Stop
        $Os=Get-CimInstance Win32_OperatingSystem -ErrorAction Stop
        $All=@(Get-Process -ErrorAction SilentlyContinue)
        $Names=@('python','postgres','node','java')
        $Summary=@($All | Where-Object { $Names -contains $_.ProcessName.ToLowerInvariant() })
        $TotalMb=[math]::Round([double]$Os.TotalVisibleMemorySize/1024,1)
        $FreeMb=[math]::Round([double]$Os.FreePhysicalMemory/1024,1)
        $Records.Add([pscustomobject]@{
            Fecha=(Get-Date).ToString('o');CPU_Percent=[math]::Round((($Cpu | Measure-Object -Property LoadPercentage -Average).Average),1)
            RAM_Total_MB=$TotalMb;RAM_Usada_MB=($TotalMb-$FreeMb)
            Procesos_Observados=$Summary.Count
            Memoria_Procesos_MB=[math]::Round((($Summary | Measure-Object -Property WorkingSet64 -Sum).Sum)/1MB,1)
        })
    } catch { Write-Warning "No se pudo leer un contador del sistema: $_" }
    Start-Sleep -Seconds $CadaSegundos
}
$Records | Export-Csv -Path $Output -NoTypeInformation -Encoding UTF8 -Delimiter ';'
Write-Host "Muestras reales de recursos guardadas: $Output" -ForegroundColor Green
