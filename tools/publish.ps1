# Publica en GitHub: el código (rama main) y el repositorio de Kodi (rama gh-pages, servida por
# GitHub Pages en https://salva-g.github.io/telon/). Sube antes la versión en addon.xml.
# El token (fine-grained, permisos Contents y Pages) se lee de ~/.ssh/github_token; nunca va al repositorio.
param([string]$Git = 'S:\Software\mingit\cmd\git.exe')
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$base = 'https://salva-g.github.io/telon'
$remote = 'https://github.com/Salva-G/telon.git'
$tok = (Get-Content "$env:USERPROFILE\.ssh\github_token" -Raw).Trim()
$auth = "http.https://github.com/.extraheader=AUTHORIZATION: basic " + [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("x-access-token:$tok"))

& $Git -C $root -c $auth push -q $remote HEAD:refs/heads/main
& "$root\tools\repo.ps1" -BaseUrl $base | Out-Null

# gh-pages: una sola versión publicada, sin historia (se sobrescribe cada vez)
$w = Join-Path ([IO.Path]::GetTempPath()) 'telon-gh-pages'
if (Test-Path $w) { Remove-Item $w -Recurse -Force }
Copy-Item "$root\dist\repo" $w -Recurse
$ver = ([xml](Get-Content "$root\addon.xml" -Raw)).addon.version
& $Git -C $w init -q -b gh-pages
& $Git -C $w add -A
& $Git -C $w -c user.name=Salva -c user.email=salva@nas.local commit -q -m "repositorio de Kodi: skin.telon $ver"
& $Git -C $w -c $auth push -q -f $remote gh-pages
Remove-Item $w -Recurse -Force
"Publicado skin.telon $ver en $base/ (GitHub Pages tarda un minuto en actualizarse)"
