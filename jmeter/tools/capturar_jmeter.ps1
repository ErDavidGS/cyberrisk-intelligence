param([Parameter(Mandatory=$true)][string]$Etiqueta,[int]$N=0,[int]$EsperaSegundos=6)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$Root=Split-Path $PSScriptRoot -Parent
$Folder=Join-Path $Root 'evidencias\capturas'
New-Item -ItemType Directory -Path $Folder -Force | Out-Null
$Safe=($Etiqueta -replace '[^a-zA-Z0-9_-]','_')
Write-Host "Cambia ahora a la ventana real de Apache JMeter en tema claro. Captura en $EsperaSegundos segundos."
Start-Sleep -Seconds $EsperaSegundos
$Screen=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$Bitmap=New-Object System.Drawing.Bitmap($Screen.Width,$Screen.Height)
$Graphic=[System.Drawing.Graphics]::FromImage($Bitmap)
try {
    $Graphic.CopyFromScreen($Screen.Location,[System.Drawing.Point]::Empty,$Screen.Size)
    $File=Join-Path $Folder ('JMETER_'+$Safe+'_N'+$N+'_'+(Get-Date -Format 'yyyyMMdd_HHmmss')+'.png')
    $Bitmap.Save($File,[System.Drawing.Imaging.ImageFormat]::Png)
    Write-Host "Captura real guardada en: $File" -ForegroundColor Green
} finally { $Graphic.Dispose(); $Bitmap.Dispose() }
