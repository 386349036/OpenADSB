param(
    [ValidateRange(-90, 90)][double]$Latitude,
    [ValidateRange(-180, 180)][double]$Longitude
)

$ErrorActionPreference = 'Stop'
$hasLatitude = $PSBoundParameters.ContainsKey('Latitude')
$hasLongitude = $PSBoundParameters.ContainsKey('Longitude')
if ($hasLatitude -ne $hasLongitude) { throw 'Specify Latitude and Longitude together.' }
$root = $PSScriptRoot
$runtime = Join-Path $root 'runtime'
$downloads = Join-Path $root 'downloads'
New-Item -ItemType Directory -Force -Path $runtime, $downloads | Out-Null

$python = Get-Command python.exe -ErrorAction SilentlyContinue | Select-Object -First 1
$pythonArgs = @()
if (!$python) {
    $python = Get-Command py.exe -ErrorAction Stop | Select-Object -First 1
    $pythonArgs = @('-3')
}
$pythonPath = & $python.Source @pythonArgs -c 'import sys; print(sys.executable)'
if ($LASTEXITCODE -ne 0 -or !$pythonPath) { throw 'Python 3 could not be located.' }

$release = Join-Path $downloads 'Dump1090-for-Windows-1.0.1-x64.zip'
if (!(Test-Path -LiteralPath $release)) {
    Invoke-WebRequest 'https://github.com/gvanem/Dump1090/releases/download/v1.0.1/Dump1090-for-Windows-1.0.1-x64.zip' -OutFile $release
}
if (!(Test-Path -LiteralPath (Join-Path $runtime 'dump1090.exe'))) {
    Expand-Archive -LiteralPath $release -DestinationPath $runtime
}

$databaseZip = Join-Path $downloads 'aircraftDatabase.zip'
if (!(Test-Path -LiteralPath $databaseZip)) {
    Invoke-WebRequest 'https://s3.opensky-network.org/data-samples/metadata/aircraftDatabase.zip' -OutFile $databaseZip
}
$dumpCache = Join-Path $env:TEMP 'dump1090'
New-Item -ItemType Directory -Force -Path $dumpCache | Out-Null
Copy-Item -LiteralPath $databaseZip -Destination (Join-Path $dumpCache 'aircraft-database-temp.zip') -Force
$aircraftCsv = Join-Path $runtime 'aircraft-database.csv'
if (!(Test-Path -LiteralPath $aircraftCsv)) {
    $zip = [System.IO.Compression.ZipFile]::OpenRead($databaseZip)
    try {
        $entry = $zip.Entries | Where-Object Name -eq 'aircraftDatabase.csv' | Select-Object -First 1
        if (!$entry) { throw 'Aircraft CSV was not found in the OpenSky archive.' }
        [System.IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $aircraftCsv)
        (Get-Item -LiteralPath $aircraftCsv).LastWriteTime = Get-Date
    } finally {
        $zip.Dispose()
    }
}

$config = Join-Path $runtime 'dump1090.cfg'
$settings = (Get-Content -LiteralPath $config -Raw) -replace '(?m)^location\s*=.*','location = no'
if ($hasLatitude) {
    $latitudeText = $Latitude.ToString([Globalization.CultureInfo]::InvariantCulture)
    $longitudeText = $Longitude.ToString([Globalization.CultureInfo]::InvariantCulture)
    $settings = $settings -replace '(?m)^homepos\s*=.*',"homepos = $latitudeText,$longitudeText"
    @{latitude = $Latitude; longitude = $Longitude} | ConvertTo-Json |
        Set-Content -LiteralPath (Join-Path $runtime 'station.json') -Encoding utf8
}
Set-Content -LiteralPath $config -Value $settings -NoNewline
$map = Join-Path $runtime 'web_root-Tar1090'
$mapConfig = Join-Path $map 'config.js'
$mapSettings = Get-Content -LiteralPath $mapConfig -Raw
if ($hasLatitude) {
    $mapSettings = $mapSettings -replace '(?m)^[ \t]*(?://[ \t]*)?DefaultCenterLat\s*=.*',"DefaultCenterLat = $latitudeText;" -replace '(?m)^[ \t]*(?://[ \t]*)?DefaultCenterLon\s*=.*',"DefaultCenterLon = $longitudeText;"
} elseif (!(Test-Path -LiteralPath (Join-Path $runtime 'station.json'))) {
    $mapSettings = $mapSettings -replace '(?m)^[ \t]*(?://[ \t]*)?DefaultCenterLat\s*=.*','DefaultCenterLat = 0;' -replace '(?m)^[ \t]*(?://[ \t]*)?DefaultCenterLon\s*=.*','DefaultCenterLon = 0;'
}
Set-Content -LiteralPath $mapConfig -Value $mapSettings -NoNewline
Copy-Item -Path (Join-Path $root 'overlay/*') -Destination $map -Recurse -Force
Copy-Item -Path (Join-Path $root 'adsb-history.py'), (Join-Path $root 'adsb-control.html'), (Join-Path $root 'localize-zh.py'), (Join-Path $root 'flight_radar_feed.py') -Destination $runtime
$dependencies = Join-Path $runtime 'sdk-deps'
& $pythonPath -m pip install --disable-pip-version-check --target $dependencies -r (Join-Path $root 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Installing FlightRadarAPI failed.' }
Push-Location -LiteralPath $runtime
try {
    & $pythonPath './localize-zh.py'
    if ($LASTEXITCODE -ne 0) { throw 'Localizing the map failed.' }
} finally {
    Pop-Location
}
$pythonwPath = Join-Path (Split-Path $pythonPath) 'pythonw.exe'
if (!(Test-Path -LiteralPath $pythonwPath)) { $pythonwPath = $pythonPath }
Set-Content -LiteralPath (Join-Path $runtime 'python-path.txt') -Value $pythonwPath -Encoding Default
