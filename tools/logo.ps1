# Genera el logo (opción G: símbolo del escenario + «TELON») y el icono del skin.
#   media/logo.png      símbolo y palabra, fondo transparente (cabecera e intro)
#   resources/icon.png  símbolo solo sobre fondo oscuro, 512×512 (icono del complemento)
# Uso: pwsh tools/logo.ps1   (Windows: usa System.Drawing y la letra del propio skin)
Add-Type -AssemblyName System.Drawing
$root = Split-Path $PSScriptRoot -Parent
$red = [Drawing.Color]::FromArgb(255, 0xD8, 0x1E, 0x2A)
$inner = [Drawing.Color]::FromArgb(255, 0x2A, 0x05, 0x08)
$white = [Drawing.Color]::FromArgb(255, 0xF2, 0xF2, 0xF2)

function New-Canvas($w, $h) {
    $bmp = New-Object Drawing.Bitmap $w, $h, ([Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAliasGridFit'; $g.PixelOffsetMode = 'HighQuality'
    return $bmp, $g
}

# Símbolo: aro rojo con fondo granate y dos paños de telón. Medidas en unidades del boceto
# (radio 30), escaladas por $k y centradas en ($cx,$cy).
function Draw-Symbol($g, $cx, $cy, $k) {
    $r = 30 * $k
    $g.FillEllipse((New-Object Drawing.SolidBrush $inner), $cx - $r, $cy - $r, 2 * $r, 2 * $r)
    # Paños: anchos arriba, recogidos a los lados abajo; recortados al interior del aro
    $clip = New-Object Drawing.Drawing2D.GraphicsPath
    $clip.AddEllipse($cx - $r, $cy - $r, 2 * $r, 2 * $r)
    $g.SetClip($clip)
    $brush = New-Object Drawing.SolidBrush $red
    foreach ($s in -1, 1) {
        # paño izquierdo del boceto G (x negativa): cae desde arriba hacia el centro; el derecho es su reflejo
        $pts = foreach ($xy in @(@(-21, -22), @(-11, -12), @(-8, 8), @(-3, 25), @(-16, 19), @(-22, 4), @(-24, -9))) {
            New-Object Drawing.PointF ([single]($cx + $s * $xy[0] * $k)), ([single]($cy + $xy[1] * $k))
        }
        $path = New-Object Drawing.Drawing2D.GraphicsPath
        $path.AddBezier($pts[0], $pts[1], $pts[2], $pts[3])
        $path.AddLine($pts[3], $pts[4])
        $path.AddBezier($pts[4], $pts[5], $pts[6], $pts[0])
        $path.CloseFigure()
        $g.FillPath($brush, $path)
    }
    $g.ResetClip()
    $pen = New-Object Drawing.Pen $red, (7 * $k)
    $g.DrawEllipse($pen, $cx - $r, $cy - $r, 2 * $r, 2 * $r)
}

$fonts = New-Object Drawing.Text.PrivateFontCollection
$fonts.AddFontFile((Join-Path $root 'fonts\NotoSans-Regular.ttf'))
$family = $fonts.Families[0]

# Logo: 780×256 (se muestra a 195×64 en la cabecera; a 4x se ve nítido también en la intro)
$bmp, $g = New-Canvas 780 256
Draw-Symbol $g 128 128 3.4
$font = New-Object Drawing.Font $family, 120, ([Drawing.FontStyle]::Regular), ([Drawing.GraphicsUnit]::Pixel)
$fmt = [Drawing.StringFormat]::GenericTypographic
$x = 268; $track = 26
foreach ($ch in 'TELON'.ToCharArray()) {
    $g.DrawString([string]$ch, $font, (New-Object Drawing.SolidBrush $white), $x, 52, $fmt)
    $x += $g.MeasureString([string]$ch, $font, 1000, $fmt).Width + $track
}
$g.Dispose(); $bmp.Save((Join-Path $root 'media\logo.png'), [Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
"logo: ancho usado {0:N0} px de 780" -f ($x - $track)

# Icono: 512×512, fondo oscuro del skin con esquinas redondeadas
$bmp, $g = New-Canvas 512 512
$bg = New-Object Drawing.Drawing2D.GraphicsPath; $rr = 72
$bg.AddArc(0, 0, $rr, $rr, 180, 90); $bg.AddArc(512 - $rr, 0, $rr, $rr, 270, 90)
$bg.AddArc(512 - $rr, 512 - $rr, $rr, $rr, 0, 90); $bg.AddArc(0, 512 - $rr, $rr, $rr, 90, 90); $bg.CloseFigure()
$g.FillPath((New-Object Drawing.SolidBrush ([Drawing.Color]::FromArgb(255, 0x14, 0x14, 0x14))), $bg)
Draw-Symbol $g 256 256 6.4
$g.Dispose(); $bmp.Save((Join-Path $root 'resources\icon.png'), [Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
'icono: 512x512'
