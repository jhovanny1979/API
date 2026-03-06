param(
  [switch]$OpenBrowser
)

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$pidFile = Join-Path $root '.localhost-bg.pids.json'

function Test-Url([string]$url) {
  try {
    $null = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
    return $true
  } catch {
    return $false
  }
}

function Get-ListeningPid([int]$port) {
  $lines = netstat -ano | Select-String "127.0.0.1:$port\s+.*LISTENING\s+(\d+)"
  foreach ($line in $lines) {
    $m = [regex]::Match($line.ToString(), 'LISTENING\s+(\d+)')
    if ($m.Success) { return [int]$m.Groups[1].Value }
  }
  return $null
}

function Get-PythonPath {
  $py = Get-Command python -ErrorAction SilentlyContinue
  if (-not $py) { throw 'No se encontro Python en PATH.' }
  return $py.Source
}

$pythonExe = Get-PythonPath

$apiUp = Test-Url 'http://127.0.0.1:5501/api/aprobaciones'
$webUp = Test-Url 'http://127.0.0.1:5500/'
$gqlUp = Test-Url 'http://127.0.0.1:5502/graphql'

if (-not $apiUp) {
  $apiLog = Join-Path $root 'api-server.log'
  $apiErr = Join-Path $root 'api-server.err.log'
  $apiCmd = "/c cd /d ""$root"" && ""$pythonExe"" api_excel_local.py 1>>""$apiLog"" 2>>""$apiErr"""
  $null = Start-Process -FilePath 'cmd.exe' -ArgumentList $apiCmd -WorkingDirectory $root -WindowStyle Hidden -PassThru
}

if (-not $webUp) {
  $webLog = Join-Path $root 'http-server.log'
  $webErr = Join-Path $root 'http-server.err.log'
  $webCmd = "/c cd /d ""$root"" && ""$pythonExe"" -m http.server 5500 --bind 127.0.0.1 1>>""$webLog"" 2>>""$webErr"""
  $null = Start-Process -FilePath 'cmd.exe' -ArgumentList $webCmd -WorkingDirectory $root -WindowStyle Hidden -PassThru
}

if (-not $gqlUp) {
  $gqlLog = Join-Path $root 'graphql-server.log'
  $gqlErr = Join-Path $root 'graphql-server.err.log'
  $gqlCmd = "/c cd /d ""$root"" && ""$pythonExe"" api_graphql_sheets.py 1>>""$gqlLog"" 2>>""$gqlErr"""
  $null = Start-Process -FilePath 'cmd.exe' -ArgumentList $gqlCmd -WorkingDirectory $root -WindowStyle Hidden -PassThru
}

$ready = $false
for ($i = 0; $i -lt 20; $i++) {
  $webOk = Test-Url 'http://127.0.0.1:5500/'
  $apiOk = Test-Url 'http://127.0.0.1:5501/api/aprobaciones'
  $gqlOk = Test-Url 'http://127.0.0.1:5502/graphql'
  if ($webOk -and $apiOk -and $gqlOk) {
    $ready = $true
    break
  }
  Start-Sleep -Milliseconds 400
}

if (-not $ready) {
  throw 'No se pudo iniciar localhost en puertos 5500/5501/5502. Ejecuta detener-localhost-background.bat y vuelve a intentar.'
}

$state = [pscustomobject]@{
  web_pid    = Get-ListeningPid 5500
  api_pid    = Get-ListeningPid 5501
  gql_pid    = Get-ListeningPid 5502
  started_at = (Get-Date).ToString('o')
}
$state | ConvertTo-Json | Set-Content -Path $pidFile -Encoding UTF8

if ($OpenBrowser) {
  Start-Process 'http://127.0.0.1:5500/formulario-aprobacion-pagos.html'
}

Write-Output 'Servicios en background iniciados.'
Write-Output 'Formulario pagos: http://127.0.0.1:5500/formulario-aprobacion-pagos.html'
Write-Output 'Formulario usuarios: http://127.0.0.1:5500/formulario-usuarios.html'
Write-Output 'GraphQL (Altair): http://127.0.0.1:5502/graphql'
Write-Output ('Excel local: ' + (Join-Path $root 'aprobaciones_local.xlsx'))
