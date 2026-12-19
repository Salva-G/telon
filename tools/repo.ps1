# Genera el repositorio de Kodi en dist/repo, listo para publicar tal cual (GitHub Pages o cualquier web):
#   repository.telon-<v>.zip            el que se instala a mano (también enlazado en index.html)
#   <id>/<id>-<v>.zip, <id>/icon...     lo que Kodi descarga del repositorio
#   addons.xml, addons.xml.md5          el índice
# Uso: pwsh tools/repo.ps1 -BaseUrl https://<usuario>.github.io/<repo>
param([Parameter(Mandatory)][string]$BaseUrl)
$ErrorActionPreference = 'Stop'
$BaseUrl = $BaseUrl.TrimEnd('/')
$root = Split-Path $PSScriptRoot -Parent
$out = Join-Path $root 'dist\repo'
if (Test-Path $out) { Remove-Item $out -Recurse -Force }
New-Item -ItemType Directory -Force $out | Out-Null
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem

function New-AddonZip($id, $version, $files) {
    # $files: @{ 'ruta/en/zip' = 'ruta local' o [byte[]] }
    New-Item -ItemType Directory -Force "$out\$id" | Out-Null
    $zip = "$out\$id\$id-$version.zip"
    $z = [System.IO.Compression.ZipFile]::Open($zip, 'Create')
    try {
        foreach ($k in $files.Keys) {
            $v = $files[$k]
            if ($v -is [byte[]]) { $e = $z.CreateEntry("$id/$k", 'Optimal'); $s = $e.Open(); $s.Write($v, 0, $v.Length); $s.Dispose() }
            else { [void][System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($z, $v, "$id/$k", 'Optimal') }
        }
    } finally { $z.Dispose() }
    return $zip
}
$utf8 = New-Object System.Text.UTF8Encoding $false

# Skin: el mismo zip que tools/build.ps1, más icono y fondo sueltos para el navegador de Kodi
$skinXml = Get-Content "$root\addon.xml" -Raw
$skinVer = ([xml]$skinXml).addon.version
$built = & "$root\tools\build.ps1"
New-Item -ItemType Directory -Force "$out\skin.telon\resources" | Out-Null
Copy-Item $built "$out\skin.telon\skin.telon-$skinVer.zip"
Copy-Item "$root\resources\icon.png", "$root\resources\fanart.jpg" "$out\skin.telon\resources\"

# Repositorio: addon.xml con la dirección pública
$repoXml = (Get-Content "$root\repository.telon\addon.xml" -Raw).Replace('@BASE@', $BaseUrl)
$repoVer = ([xml]$repoXml).addon.version
$repoZip = New-AddonZip 'repository.telon' $repoVer @{ 'addon.xml' = $utf8.GetBytes($repoXml); 'icon.png' = "$root\resources\icon.png" }
Copy-Item "$root\resources\icon.png" "$out\repository.telon\icon.png"
Copy-Item $repoZip "$out\repository.telon-$repoVer.zip"

# Índice: los <addon> de los dos addon.xml, sin cabecera ni comentarios
$body = foreach ($x in $skinXml, $repoXml) {
    $d = [xml]$x; $d.addon.OuterXml
}
$addons = "<?xml version=`"1.0`" encoding=`"UTF-8`" standalone=`"yes`"?>`n<addons>`n" + ($body -join "`n") + "`n</addons>`n"
[IO.File]::WriteAllText("$out\addons.xml", $addons, $utf8)
$md5 = (Get-FileHash "$out\addons.xml" -Algorithm MD5).Hash.ToLower()
[IO.File]::WriteAllText("$out\addons.xml.md5", $md5, $utf8)

# Página para el gestor de archivos de Kodi (y para quien abra la dirección en un navegador)
$html = @"
<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Telon - Kodi repository</title></head>
<body>
<h1>Telon</h1>
<p>Kodi: Ajustes › Explorador de archivos › Añadir fuente › <code>$BaseUrl/</code>, luego Complementos › Instalar desde un archivo zip.</p>
<p><a href="repository.telon-$repoVer.zip">repository.telon-$repoVer.zip</a></p>
</body></html>
"@
[IO.File]::WriteAllText("$out\index.html", $html, $utf8)
[IO.File]::WriteAllText("$out\.nojekyll", '', $utf8)
Get-ChildItem $out -Recurse -File | ForEach-Object { $_.FullName.Substring($out.Length + 1) }
