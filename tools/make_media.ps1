# Genera las texturas del skin (PNG blancos que se tiñen con colordiffuse).
# Uso: pwsh tools/make_media.ps1   (Windows, usa System.Drawing)
Add-Type -AssemblyName System.Drawing
$root  = Split-Path $PSScriptRoot -Parent
$media = Join-Path $root 'media'
$res   = Join-Path $root 'resources'

function New-Canvas($w, $h) {
    $b = New-Object System.Drawing.Bitmap $w, $h, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($b)
    $g.SmoothingMode = 'AntiAlias'; $g.PixelOffsetMode = 'HighQuality'; $g.Clear([System.Drawing.Color]::Transparent)
    return $b, $g
}
function Save($b, $g, $name, $dir = $media) { $g.Dispose(); $b.Save((Join-Path $dir $name), [System.Drawing.Imaging.ImageFormat]::Png); $b.Dispose() }
function RoundPath($x, $y, $w, $h, $r) {
    $p = New-Object System.Drawing.Drawing2D.GraphicsPath
    $d = $r * 2
    $p.AddArc($x, $y, $d, $d, 180, 90); $p.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
    $p.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90); $p.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
    $p.CloseFigure(); return $p
}
$W = [System.Drawing.Brushes]::White
function Pen($w) { $p = New-Object System.Drawing.Pen ([System.Drawing.Color]::White), $w; $p.StartCap = 'Round'; $p.EndCap = 'Round'; $p.LineJoin = 'Round'; return $p }

# Básicos
$b, $g = New-Canvas 16 16; $g.Clear([System.Drawing.Color]::White); Save $b $g 'white.png'
$b, $g = New-Canvas 64 64; $g.FillPath($W, (RoundPath 0 0 63 63 10)); Save $b $g 'rounded.png'
$b, $g = New-Canvas 64 64; $g.DrawPath((Pen 4), (RoundPath 2 2 59 59 11)); Save $b $g 'ring.png'
$b, $g = New-Canvas 64 64; $g.FillEllipse($W, 0, 0, 63, 63); Save $b $g 'pill.png'
$b, $g = New-Canvas 128 128; $g.FillEllipse($W, 1, 1, 125, 125); Save $b $g 'circle.png'
$b, $g = New-Canvas 128 128; $g.DrawEllipse((Pen 4), 3, 3, 121, 121); Save $b $g 'circle_ring.png'

# Máscaras de esquinas redondeadas (se usan como diffuse, coste cero en GPU)
$b, $g = New-Canvas 380 214; $g.FillPath($W, (RoundPath 0 0 379 213 10)); Save $b $g 'mask_card.png'
$b, $g = New-Canvas 260 390; $g.FillPath($W, (RoundPath 0 0 259 389 10)); Save $b $g 'mask_poster.png'

# Subrayado de la pestaña activa
$b, $g = New-Canvas 64 64; $g.FillPath($W, (RoundPath 18 57 28 5 2)); Save $b $g 'underline.png'

# Degradados (blanco con alfa: se tiñen con colordiffuse, "bg" en pantallas de menú y negro sobre vídeo)
$b, $g = New-Canvas 512 8
for ($x = 0; $x -lt 512; $x++) { $a = [int](255 * [math]::Pow(1 - $x / 511, 1.6)); $g.FillRectangle((New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb($a, 255, 255, 255))), $x, 0, 1, 8) }
Save $b $g 'grad_left.png'
$b, $g = New-Canvas 8 512
for ($y = 0; $y -lt 512; $y++) { $a = [int](255 * [math]::Pow($y / 511, 1.4)); $g.FillRectangle((New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb($a, 255, 255, 255))), 0, $y, 8, 1) }
Save $b $g 'grad_bottom.png'
$b, $g = New-Canvas 8 256
for ($y = 0; $y -lt 256; $y++) { $a = [int](220 * [math]::Pow(1 - $y / 255, 1.5)); $g.FillRectangle((New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb($a, 255, 255, 255))), 0, $y, 8, 1) }
Save $b $g 'grad_top.png'

# Iconos 96x96
function Icon($name, [scriptblock]$draw) { $b, $g = New-Canvas 96 96; & $draw $g; Save $b $g "icon_$name.png" }
Icon play  { param($g) $g.FillPolygon($W, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(26, 14), [System.Drawing.PointF]::new(80, 48), [System.Drawing.PointF]::new(26, 82))) }
Icon pause { param($g) $g.FillRectangle($W, 22, 16, 18, 64); $g.FillRectangle($W, 56, 16, 18, 64) }
Icon stop  { param($g) $g.FillRectangle($W, 20, 20, 56, 56) }
Icon check { param($g) $p = Pen 9; $g.DrawLines($p, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(16, 50), [System.Drawing.PointF]::new(38, 72), [System.Drawing.PointF]::new(80, 26))) }
Icon info  { param($g) $g.DrawEllipse((Pen 6), 8, 8, 80, 80); $g.FillEllipse($W, 43, 24, 10, 10); $g.FillRectangle($W, 43, 40, 10, 32) }
Icon search { param($g) $p = Pen 9; $g.DrawEllipse($p, 12, 12, 50, 50); $g.DrawLine($p, 56, 56, 82, 82) }
Icon gear  { param($g) $p = Pen 10; for ($i = 0; $i -lt 8; $i++) { $a = $i * [math]::PI / 4; $g.DrawLine($p, 48 + 26 * [math]::Cos($a), 48 + 26 * [math]::Sin($a), 48 + 38 * [math]::Cos($a), 48 + 38 * [math]::Sin($a)) }; $g.DrawEllipse((Pen 9), 22, 22, 52, 52) }
Icon rew   { param($g) $g.FillPolygon($W, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(48, 20), [System.Drawing.PointF]::new(8, 48), [System.Drawing.PointF]::new(48, 76))); $g.FillPolygon($W, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(88, 20), [System.Drawing.PointF]::new(48, 48), [System.Drawing.PointF]::new(88, 76))) }
Icon ffwd  { param($g) $g.FillPolygon($W, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(8, 20), [System.Drawing.PointF]::new(48, 48), [System.Drawing.PointF]::new(8, 76))); $g.FillPolygon($W, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(48, 20), [System.Drawing.PointF]::new(88, 48), [System.Drawing.PointF]::new(48, 76))) }
Icon next  { param($g) $g.FillPolygon($W, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(16, 18), [System.Drawing.PointF]::new(64, 48), [System.Drawing.PointF]::new(16, 78))); $g.FillRectangle($W, 66, 18, 12, 60) }
Icon subs  { param($g) $g.DrawPath((Pen 6), (RoundPath 8 18 80 60 10)); $p = Pen 7; $g.DrawLine($p, 22, 46, 46, 46); $g.DrawLine($p, 56, 46, 74, 46); $g.DrawLine($p, 22, 62, 36, 62); $g.DrawLine($p, 46, 62, 74, 62) }
Icon audio { param($g) $g.FillPolygon($W, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(10, 36), [System.Drawing.PointF]::new(28, 36), [System.Drawing.PointF]::new(50, 16), [System.Drawing.PointF]::new(50, 80), [System.Drawing.PointF]::new(28, 60), [System.Drawing.PointF]::new(10, 60))); $p = Pen 6; $g.DrawArc($p, 44, 30, 26, 36, -60, 120); $g.DrawArc($p, 46, 18, 40, 60, -60, 120) }
Icon back  { param($g) $p = Pen 9; $g.DrawLines($p, [System.Drawing.PointF[]]@([System.Drawing.PointF]::new(58, 16), [System.Drawing.PointF]::new(26, 48), [System.Drawing.PointF]::new(58, 80))) }
Icon power { param($g) $p = Pen 8; $g.DrawArc($p, 16, 18, 64, 64, -50, 280); $g.DrawLine($p, 48, 10, 48, 46) }
Icon star  { param($g) $pts = for ($i = 0; $i -lt 10; $i++) { $r = if ($i % 2) { 18 } else { 42 }; $a = -[math]::PI / 2 + $i * [math]::PI / 5; [System.Drawing.PointF]::new(48 + $r * [math]::Cos($a), 50 + $r * [math]::Sin($a)) }; $g.FillPolygon($W, [System.Drawing.PointF[]]$pts) }

# Spinner: arco
$b, $g = New-Canvas 128 128; $g.DrawArc((Pen 10), 10, 10, 108, 108, 0, 270); Save $b $g 'spinner.png'

# Icono y fondo del complemento
$red = [System.Drawing.Color]::FromArgb(255, 229, 9, 20)
$b, $g = New-Canvas 256 256; $g.Clear([System.Drawing.Color]::FromArgb(255, 20, 20, 20))
$f = New-Object System.Drawing.Font 'Arial Black', 150, ([System.Drawing.FontStyle]::Bold), ([System.Drawing.GraphicsUnit]::Pixel)
$sf = New-Object System.Drawing.StringFormat; $sf.Alignment = 'Center'; $sf.LineAlignment = 'Center'
$g.DrawString('T', $f, (New-Object System.Drawing.SolidBrush $red), (New-Object System.Drawing.RectangleF 0, 8, 256, 256), $sf)
Save $b $g 'icon.png' $res
$b = New-Object System.Drawing.Bitmap 1920, 1080; $g = [System.Drawing.Graphics]::FromImage($b)
$lg = New-Object System.Drawing.Drawing2D.LinearGradientBrush ([System.Drawing.Point]::new(0, 0)), ([System.Drawing.Point]::new(1920, 1080)), ([System.Drawing.Color]::FromArgb(255, 60, 4, 8)), ([System.Drawing.Color]::FromArgb(255, 10, 10, 10))
$g.FillRectangle($lg, 0, 0, 1920, 1080); $g.Dispose()
$b.Save((Join-Path $res 'fanart.jpg'), [System.Drawing.Imaging.ImageFormat]::Jpeg); $b.Dispose()
Write-Output "Texturas generadas en $media"
