# Instalador para Windows 10/11: prerrequisitos (Node 20+, Python 3.10+, FFmpeg) + entorno del proyecto.
#   powershell -ExecutionPolicy Bypass -File install.ps1
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

function Has($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }
function Refresh-Path { $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User') }
function NodeOk { if (-not (Has node)) { return $false }; [int](node -p "process.versions.node.split('.')[0]") -ge 20 }
function PyOk {
  foreach ($v in '-3.12','-3.11','-3.10','-3') { if (Has py) { & py $v -c "import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)" 2>$null; if ($LASTEXITCODE -eq 0) { return $true } } }
  if (Has python) { & python -c "import sys;sys.exit(0 if sys.version_info>=(3,10) else 1)" 2>$null; return ($LASTEXITCODE -eq 0) }
  $false
}
function FfmpegOk { (Has ffmpeg) -or [bool](Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Gyan.FFmpeg*" -Recurse -Filter ffmpeg.exe -ErrorAction SilentlyContinue | Select-Object -First 1) }

if (-not (Has winget)) { throw 'No encuentro winget. Instala "App Installer" desde Microsoft Store, o instala a mano Node 20+, Python 3.10+ y FFmpeg.' }
$pkgs = @()
if (-not (NodeOk))   { $pkgs += 'OpenJS.NodeJS.LTS' }
if (-not (PyOk))     { $pkgs += 'Python.Python.3.12' }
if (-not (FfmpegOk)) { $pkgs += 'Gyan.FFmpeg' }
foreach ($p in $pkgs) {
  Write-Host "`n> Instalando $p" -ForegroundColor Cyan
  winget install -e --id $p --accept-source-agreements --accept-package-agreements
}
Refresh-Path
if (-not (NodeOk)) { throw 'Node 20+ no disponible. Cierra y abre la terminal, o instala Node desde https://nodejs.org y repite.' }
if (-not (PyOk))   { throw 'Python 3.10+ no disponible. Cierra y abre la terminal y repite.' }
Write-Host "`n> Instalando el proyecto (entorno de Python, dependencias, modelos)" -ForegroundColor Cyan
node scripts/setup.mjs
