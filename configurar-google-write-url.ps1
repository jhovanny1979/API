param(
  [Parameter(Mandatory = $true)]
  [string]$GoogleWriteUrl
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$configPath = Join-Path $root 'integraciones.json'

if ($GoogleWriteUrl -match 'output=csv') {
  throw 'La URL recibida es de solo lectura (output=csv). Debe ser la URL /exec del Web App de Apps Script.'
}

if ($GoogleWriteUrl -notmatch '/exec(\?|$)') {
  Write-Warning 'La URL no parece ser /exec. Continuo, pero valida que sea la del Web App.'
}

if (-not (Test-Path $configPath)) {
  throw 'No existe integraciones.json'
}

$config = Get-Content -Raw -Path $configPath | ConvertFrom-Json
$config.google_sheets_write_url = $GoogleWriteUrl

($config | ConvertTo-Json -Depth 10) | Set-Content -Path $configPath -Encoding UTF8

# Reinicia servicios para tomar config nueva
$stop = Join-Path $root 'detener-localhost-background.ps1'
$start = Join-Path $root 'iniciar-localhost-background.ps1'

if (Test-Path $stop) { & $stop | Out-Null }
if (Test-Path $start) { & $start | Out-Null }

Write-Output 'URL de Google Sheets actualizada y servicios reiniciados.'
Write-Output ('Nueva URL: ' + $GoogleWriteUrl)
