$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$local = Join-Path $root 'local'
$cache = Join-Path $local 'downloads'
$program = Join-Path $local 'SDRPlusPlus'
New-Item -ItemType Directory -Path $local, $cache -Force | Out-Null

function Get-OfficialDownload([string]$Url, [string]$Name) {
    $destination = Join-Path $cache $Name
    if (!(Test-Path -LiteralPath $destination)) {
        $partial = "$destination.partial"
        Invoke-WebRequest -Uri $Url -OutFile $partial -TimeoutSec 120
        Move-Item -LiteralPath $partial -Destination $destination -Force
    }
    return $destination
}

$sdr = Get-OfficialDownload 'https://github.com/AlexandreRouma/SDRPlusPlus/releases/download/nightly/sdrpp_windows_x64.zip' 'sdrpp_windows_x64.zip'
$driver = Get-OfficialDownload 'https://github.com/rtlsdrblog/rtl-sdr-blog/releases/download/V1.4.1/Release.zip' 'rtl-sdr-blog-v1.4.1.zip'
$null = Get-OfficialDownload 'https://github.com/pbatard/libwdi/releases/download/v1.5.1/zadig-2.9.exe' 'zadig-2.9.exe'

if (!(Test-Path -LiteralPath $program)) {
    Expand-Archive -LiteralPath $sdr -DestinationPath $program
}
$executables = @(Get-ChildItem -LiteralPath $program -Filter 'sdrpp.exe' -File -Recurse)
if ($executables.Count -ne 1) { throw 'Expected exactly one sdrpp.exe in the extracted SDR++ directory.' }
$app = $executables[0]
if (Get-Process -Name sdrpp -ErrorAction SilentlyContinue | Where-Object Path -eq $app.FullName) {
    throw 'Close this copy of SDR++ before running setup again.'
}
$driverDir = Join-Path $local 'driver-v1.4.1'
$dll = Join-Path $driverDir 'x64/rtlsdr.dll'
if (!(Test-Path -LiteralPath $dll)) {
    Expand-Archive -LiteralPath $driver -DestinationPath $driverDir -Force
}
Copy-Item -LiteralPath $dll -Destination (Join-Path $app.DirectoryName 'rtlsdr.dll') -Force

foreach ($name in 'config.json', 'radio_config.json') {
    $destination = Join-Path $app.DirectoryName $name
    if (!(Test-Path -LiteralPath $destination)) {
        Copy-Item -LiteralPath (Join-Path $root "profile/$name") -Destination $destination
    }
}
Set-Content -LiteralPath (Join-Path $local 'app-path.txt') -Value $app.FullName -Encoding Default
Write-Host 'SDR++ and the V4L-compatible driver are ready. For initial WinUSB setup, see sdr/README.md.'
