$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$excelFile = Join-Path $root 'aprobaciones_local.xlsx'

# 1) Detener servicios previos
& (Join-Path $root 'detener-localhost-background.ps1') | Out-Null

# 2) Validar dependencia
$hasOpenpyxl = $false
try {
  python -c "import openpyxl" | Out-Null
  $hasOpenpyxl = $true
} catch {
  $hasOpenpyxl = $false
}

if (-not $hasOpenpyxl) {
  throw 'Falta openpyxl. Ejecuta: python -m pip install --user openpyxl'
}

# 3) Respaldar y recrear excel
if (Test-Path $excelFile) {
  $backup = Join-Path $root ("aprobaciones_local_backup_" + (Get-Date -Format 'yyyyMMdd_HHmmss') + ".xlsx")
  Move-Item -Path $excelFile -Destination $backup -Force
}

python -c "import api_excel_local as a; a.ensure_workbook_(); print('OK')" | Out-Null

# 4) Iniciar servicios en background y abrir formulario
& (Join-Path $root 'iniciar-localhost-background.ps1') -OpenBrowser

Write-Output 'Reparacion completada.'
Write-Output ('Archivo Excel nuevo: ' + $excelFile)
