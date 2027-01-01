# Draws the 1200x630 share image for every guide and tool, plus logo.png.
#   pwsh scripts/og_images.ps1
Add-Type -AssemblyName System.Drawing
$root = Split-Path $PSScriptRoot -Parent
$out = Join-Path $root 'assets/img/og'
New-Item -ItemType Directory -Force $out | Out-Null
$data = Get-Content (Join-Path $root '_data/site.json') -Raw -Encoding utf8 | ConvertFrom-Json

function Get-Brush($hex) { [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($hex)) }

function Add-Logo($g, [single]$x, [single]$y, [single]$size) {
  $k = $size / 64
  $r = 28 * $k
  $p = [Drawing.Drawing2D.GraphicsPath]::new()
  $p.AddArc($x, $y, $r, $r, 180, 90); $p.AddArc($x + $size - $r, $y, $r, $r, 270, 90)
  $p.AddArc($x + $size - $r, $y + $size - $r, $r, $r, 0, 90); $p.AddArc($x, $y + $size - $r, $r, $r, 90, 90)
  $p.CloseFigure()
  $g.FillPath((Get-Brush '#0e9f6e'), $p)
  foreach ($b in @(@(18, 20, 24), @(30, 30, 14), @(42, 24, 20))) {
    $g.FillRectangle((Get-Brush '#ffffff'), $x + $b[0] * $k, $y + $b[1] * $k, 6 * $k, $b[2] * $k)
  }
  $g.FillEllipse((Get-Brush '#f5b70a'), $x + 40 * $k, $y + 10 * $k, 10 * $k, 10 * $k)
}

function New-Canvas($w, $h) {
  $bmp = [Drawing.Bitmap]::new($w, $h)
  $g = [Drawing.Graphics]::FromImage($bmp)
  $g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAliasGridFit'
  $bmp, $g
}

function Save-Card($file, $title, $label, $colour) {
  $bmp, $g = New-Canvas 1200 630
  $g.Clear([Drawing.ColorTranslator]::FromHtml('#0b1220'))
  $g.FillRectangle((Get-Brush $colour), 0, 0, 14, 630)
  Add-Logo $g 80 70 72
  $g.DrawString('iGaming & Crypto Insights', [Drawing.Font]::new('Segoe UI', 30, 'Bold', 'Pixel'), (Get-Brush '#ffffff'), 172, 84)
  $g.DrawString($label.ToUpper(), [Drawing.Font]::new('Segoe UI', 26, 'Bold', 'Pixel'), (Get-Brush '#f5b70a'), 78, 210)
  $g.DrawString($title, [Drawing.Font]::new('Segoe UI', 68, 'Bold', 'Pixel'), (Get-Brush '#ffffff'), [Drawing.RectangleF]::new(72, 255, 1060, 290))
  $g.DrawString('igamingcryptoinsights.github.io', [Drawing.Font]::new('Segoe UI', 24, 'Regular', 'Pixel'), (Get-Brush '#9aa6bd'), 78, 550)
  $bmp.Save((Join-Path $out $file), 'Png'); $g.Dispose(); $bmp.Dispose()
}

$cats = @{ news = @('iGaming news', '#be123c'); crypto = @('Crypto payments', '#7c5cff'); saas = @('iGaming platforms', '#0e9f6e'); industry = @('Betting & industry', '#2775ca') }
foreach ($x in $data.guides) { Save-Card "$($x.slug).png" $x.title $cats[$x.category][0] $cats[$x.category][1] }
foreach ($x in $data.tools) { Save-Card "$($x.slug).png" $x.title 'Free tool' '#f5b70a' }
Save-Card 'default.png' 'iGaming news and plain-English guides' 'News and guides' '#0e9f6e'

$bmp, $g = New-Canvas 512 512
$g.Clear([Drawing.Color]::Transparent)
Add-Logo $g 0 0 512
$bmp.Save((Join-Path $root 'assets/img/logo.png'), 'Png'); $g.Dispose(); $bmp.Dispose()
