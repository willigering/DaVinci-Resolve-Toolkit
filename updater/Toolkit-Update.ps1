# DaVinci Resolve Toolkit - Auto-Update
# Holt manifest.json aus dem GitHub-Repo und aktualisiert installierte Komponenten.
param([switch]$Silent)
$ErrorActionPreference = 'Stop'

$Base = $env:GD_TOOLKIT_BASE
if (-not $Base) { $Base = 'https://raw.githubusercontent.com/willigering/DaVinci-Resolve-Toolkit/main/' }
$Sup   = Join-Path $env:APPDATA 'Blackmagic Design\DaVinci Resolve\Support'
$State = Join-Path $Sup 'GD-Toolkit'
$Tit   = Join-Path $Sup 'Fusion\Templates\Edit\Titles'
$Scr   = Join-Path $Sup 'Fusion\Scripts\Utility'
$Log   = Join-Path $State 'update.log'
$Tmp   = Join-Path $env:TEMP ('gd-toolkit-' + [guid]::NewGuid().ToString('N'))

if (-not (Test-Path $State)) { New-Item -ItemType Directory -Path $State | Out-Null }

# Selbst-Update vom letzten Lauf uebernehmen
$selfNew = Join-Path $State 'Toolkit-Update.ps1.new'
if (Test-Path $selfNew) {
    try { Move-Item -Path $selfNew -Destination (Join-Path $State 'Toolkit-Update.ps1') -Force } catch { }
}

function Say([string]$msg) {
    $line = '{0:yyyy-MM-dd HH:mm:ss} {1}' -f (Get-Date), $msg
    Add-Content -Path $Log -Value $line -Encoding UTF8
    if (-not $Silent) { Write-Host $msg }
}

function Get-Remote([string]$rel, [string]$dest) {
    $enc = ($rel -split '/' | ForEach-Object { [uri]::EscapeDataString($_) }) -join '/'
    $uri = $Base + $enc + '?t=' + [guid]::NewGuid().ToString('N')
    Invoke-WebRequest -UseBasicParsing -Uri $uri -OutFile $dest -TimeoutSec 30
}

function Sync-File([string]$rel, [string]$sha, [string]$target) {
    if ((Test-Path $target) -and ((Get-FileHash -Path $target -Algorithm SHA256).Hash -ieq $sha)) { return 0 }
    $dl = Join-Path $Tmp ([guid]::NewGuid().ToString('N'))
    Get-Remote $rel $dl
    if ((Get-FileHash -Path $dl -Algorithm SHA256).Hash -ine $sha) { throw "Pruefsumme stimmt nicht: $rel" }
    $dir = Split-Path $target -Parent
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
    Copy-Item -Path $dl -Destination $target -Force
    Say ('Aktualisiert: ' + (Split-Path $target -Leaf))
    return 1
}

try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    New-Item -ItemType Directory -Path $Tmp | Out-Null

    $verFile = Join-Path $State 'version.txt'
    $local = '0.0.0'
    if (Test-Path $verFile) { $local = (Get-Content -Path $verFile -Raw).Trim() }
    $comps = @()
    $compFile = Join-Path $State 'components.txt'
    if (Test-Path $compFile) { $comps = @(Get-Content -Path $compFile | ForEach-Object { $_.Trim() }) }

    $mf = Join-Path $Tmp 'manifest.json'
    Get-Remote 'manifest.json' $mf
    $m = Get-Content -Path $mf -Raw -Encoding UTF8 | ConvertFrom-Json

    if ([version]$m.version -le [version]$local) {
        Say ('Bereits aktuell (Version ' + $local + ').')
        return
    }
    Say ('Neue Version ' + $m.version + ' gefunden (installiert: ' + $local + ').')

    $changed = 0
    if ($comps -contains 'titles') {
        $names = @()
        foreach ($f in $m.titles) {
            $leaf = Split-Path $f.path -Leaf
            $names += $leaf
            $changed += Sync-File $f.path $f.sha256 (Join-Path $Tit $leaf)
        }
        if (Test-Path $Tit) {
            Get-ChildItem -Path $Tit -Filter 'GD Titel *.setting' |
                Where-Object { $names -notcontains $_.Name } |
                ForEach-Object { Remove-Item -Path $_.FullName -Force; Say ('Entfernt: ' + $_.Name) }
        }
    }
    if ($comps -contains 'sync') {
        $changed += Sync-File $m.sync.path $m.sync.sha256 (Join-Path $Scr 'Bin-Ordner-Sync.py')
    }

    # Updater selbst: Neuerung wird beim naechsten Lauf aktiv
    $selfTarget = Join-Path $State 'Toolkit-Update.ps1'
    if ((Get-FileHash -Path $selfTarget -Algorithm SHA256).Hash -ine $m.updater.sha256) {
        $dl = Join-Path $Tmp 'self.ps1'
        Get-Remote $m.updater.path $dl
        if ((Get-FileHash -Path $dl -Algorithm SHA256).Hash -ieq $m.updater.sha256) {
            Copy-Item -Path $dl -Destination $selfNew -Force
        }
    }

    Set-Content -Path $verFile -Value $m.version -Encoding ASCII
    Say ('Update auf ' + $m.version + ' fertig (' + $changed + ' Dateien). DaVinci Resolve neu starten.')
}
catch {
    Say ('Update fehlgeschlagen: ' + $_.Exception.Message)
    if (-not $Silent) { exit 1 }
}
finally {
    if (Test-Path $Tmp) { Remove-Item -Path $Tmp -Recurse -Force -ErrorAction SilentlyContinue }
}
