$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$pidFile = Join-Path $root '.localhost-bg.pids.json'

function Get-ListeningPids([int[]]$ports) {
  $result = @()
  foreach ($port in $ports) {
    $lines = netstat -ano | Select-String "127.0.0.1:$port\s+.*LISTENING\s+(\d+)"
    foreach ($line in $lines) {
      $m = [regex]::Match($line.ToString(), 'LISTENING\s+(\d+)')
      if ($m.Success) { $result += [int]$m.Groups[1].Value }
    }
  }
  return ($result | Select-Object -Unique)
}

$ids = @()
if (Test-Path $pidFile) {
  try {
    $state = Get-Content -Raw -Path $pidFile | ConvertFrom-Json
    if ($state.web_pid) { $ids += [int]$state.web_pid }
    if ($state.api_pid) { $ids += [int]$state.api_pid }
    if ($state.gql_pid) { $ids += [int]$state.gql_pid }
  } catch {}
}

$ids += Get-ListeningPids @(5500, 5501, 5502)
$ids = $ids | Select-Object -Unique

foreach ($id in $ids) {
  try {
    $p = Get-Process -Id $id -ErrorAction SilentlyContinue
    if ($p) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
  } catch {}
}

if (Test-Path $pidFile) {
  Remove-Item -Path $pidFile -Force
}

Write-Output 'Servicios background detenidos.'
