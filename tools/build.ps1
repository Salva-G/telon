# Empaqueta el skin en dist/skin.telon-<versión>.zip (rutas con "/" para Android).
$root = Split-Path $PSScriptRoot -Parent
$version = ([xml](Get-Content "$root\addon.xml" -Raw)).addon.version
$dist = Join-Path $root 'dist'; New-Item -ItemType Directory -Force $dist | Out-Null
$zip = Join-Path $dist "skin.telon-$version.zip"
if (Test-Path $zip) { Remove-Item $zip }
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$z = [System.IO.Compression.ZipFile]::Open($zip, 'Create')
try {
    Get-ChildItem $root -Recurse -File | Where-Object { $_.FullName -notmatch '\\(tools|dist|repository\.telon)\\' } | ForEach-Object {
        $rel = 'skin.telon/' + $_.FullName.Substring($root.Length + 1).Replace('\', '/')
        [void][System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z, $_.FullName, $rel, 'Optimal')
    }
} finally { $z.Dispose() }
Write-Output $zip
