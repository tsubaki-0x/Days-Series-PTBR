$ErrorActionPreference = 'Stop'

$OutputScript = Join-Path $PSScriptRoot 'SAIDA\rUGP.rio'
$ReportPath = Join-Path $PSScriptRoot 'SAIDA\RELATORIO_REPACK.json'
$FontPayload = Join-Path $PSScriptRoot 'fonte\dialog_ptbr_solid.rfr'
$ExpectedSource = '91c001143e37ff7659f286d97c33c02a8e65d075a3a68c4ca6573d3ec4426d51'
$ExpectedFont = 'cccc0bb4177c3b7c44f7cf622cb34e5327afd990e1cda30b99ff1f1423fb59a3'
$KnownFonts = @(
    '215d15d4c65728a485716d67752be3a4113fd1113ceeda25c9cc1c8cf07699a4',
    'f8f3d73242ddac9b9c79ebac77178963de1ad646f112e5537c1e7ef7650a16c1',
    'b69b6d42685dd6ec01cac1b887ee3f40a3d9317665bdf0539684653e84ad5be7',
    'cc81cc8efc2c242d71466db8185c5406afbc126b94965f754b00bd9b72debc9c',
    $ExpectedFont
)

function Get-Hash([string]$Path) {
    return (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash.ToLowerInvariant()
}

if (-not (Test-Path -LiteralPath $OutputScript -PathType Leaf)) {
    throw 'ERRO: execute 06_REPACK_RUGP_RIO.bat primeiro.'
}
if (-not (Test-Path -LiteralPath $ReportPath -PathType Leaf)) {
    throw 'ERRO: SAIDA\RELATORIO_REPACK.json ausente.'
}
$Report = Get-Content -LiteralPath $ReportPath -Raw -Encoding UTF8 | ConvertFrom-Json
if (-not $Report.all_checks_pass) { throw 'ERRO: o relatorio do repack nao esta aprovado.' }
if ((Get-Hash $OutputScript) -ne $Report.output.sha256) { throw 'ERRO: rUGP.rio de saida corrompido.' }
if ((Get-Hash $FontPayload) -ne $ExpectedFont) { throw 'ERRO: fonte PT-BR corrompida.' }
if ($Report.source.sha256 -ne $ExpectedSource) { throw 'ERRO: o repack nao foi feito a partir da referencia rUGP 5.7 esperada.' }

$GameRoot = (Read-Host 'Pasta raiz do jogo (ex.: E:\SummerDays)').Trim('"')
$ExeDir = Join-Path $GameRoot 'EXE'
$Engine = Join-Path $ExeDir 'rUGP.exe'
$Target = Join-Path $ExeDir 'rUGP.rio'
if (-not (Test-Path -LiteralPath $Engine -PathType Leaf)) { throw "ERRO: rUGP.exe nao encontrado em $ExeDir" }
if (-not (Test-Path -LiteralPath $Target -PathType Leaf)) { throw 'ERRO: rUGP.rio do jogo nao encontrado.' }

$CurrentHash = Get-Hash $Target
if ($CurrentHash -ne $Report.source.sha256 -and $CurrentHash -ne $Report.output.sha256) {
    throw "ERRO: rUGP.rio instalado nao e o original esperado nem a propria saida validada. Hash: $CurrentHash"
}

$Backup = Join-Path $ExeDir 'rUGP.pre_final_toolkit.rio'
if ($CurrentHash -eq $Report.source.sha256 -and -not (Test-Path -LiteralPath $Backup)) {
    Copy-Item -LiteralPath $Target -Destination $Backup
    Write-Host "[backup criado] $Backup"
}

$FontDirs = @(
    (Join-Path $ExeDir 'rUGP.rio.Op\_rUGPInstallFont.Op'),
    (Join-Path $GameRoot '_rUGPInstallFont.Op')
)
$FontCount = 0
foreach ($Dir in $FontDirs) {
    if (-not (Test-Path -LiteralPath $Dir -PathType Container)) { continue }
    $Matches = @(Get-ChildItem -LiteralPath $Dir -File -Filter '*.rfr' | Where-Object {
        $KnownFonts -contains (Get-Hash $_.FullName)
    })
    if ($Matches.Count -ne 1) { continue }
    $FontTarget = $Matches[0].FullName
    $FontBackup = $FontTarget + '.pre_final_toolkit.bak'
    if ((Get-Hash $FontTarget) -ne $ExpectedFont -and -not (Test-Path -LiteralPath $FontBackup)) {
        Copy-Item -LiteralPath $FontTarget -Destination $FontBackup
    }
    Copy-Item -LiteralPath $FontPayload -Destination $FontTarget -Force
    if ((Get-Hash $FontTarget) -ne $ExpectedFont) { throw "ERRO ao verificar fonte: $FontTarget" }
    $FontCount++
}
if ($FontCount -eq 0) {
    throw 'ERRO: nenhuma fonte ativa reconhecida foi encontrada. Nao instale o script sem a fonte PT-BR.'
}

Copy-Item -LiteralPath $OutputScript -Destination $Target -Force
if ((Get-Hash $Target) -ne $Report.output.sha256) { throw 'ERRO: verificacao final do script falhou.' }
Write-Host ''
Write-Host '[SCRIPT PT-BR INSTALADO E VERIFICADO]'
Write-Host 'Abra por EXE\rUGP.exe. Se usar o launcher, mantenha Safe Mode desativado para ter som.'
