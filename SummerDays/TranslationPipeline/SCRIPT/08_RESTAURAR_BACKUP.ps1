$ErrorActionPreference = 'Stop'
$GameRoot = (Read-Host 'Pasta raiz do jogo (ex.: E:\SummerDays)').Trim('"')
$ExeDir = Join-Path $GameRoot 'EXE'
$Target = Join-Path $ExeDir 'rUGP.rio'
$Backup = Join-Path $ExeDir 'rUGP.pre_final_toolkit.rio'
if (-not (Test-Path -LiteralPath $Backup -PathType Leaf)) { throw 'Backup rUGP.pre_final_toolkit.rio nao encontrado.' }
Copy-Item -LiteralPath $Backup -Destination $Target -Force
Write-Host '[rUGP.rio original restaurado]'
Write-Host 'Obs.: backups .pre_final_toolkit.bak de fonte sao preservados e podem ser restaurados manualmente se necessario.'
