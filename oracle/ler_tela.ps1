# Lê pedaços de uma imagem com o leitor de texto do Windows. Entrada: NTZ_TELA e NTZ_REGIOES (nome,x,y,largura,altura,ampliação;...)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
$espera = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
function Esperar($op, $tipo) { $t = $espera.MakeGenericMethod($tipo).Invoke($null, @($op)); $t.Wait(); $t.Result }
$arq = Esperar ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:NTZ_TELA)) ([Windows.Storage.StorageFile])
$fluxo = Esperar ($arq.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$dec = Esperar ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($fluxo)) ([Windows.Graphics.Imaging.BitmapDecoder])
$ocr = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $ocr) { throw 'sem-ocr' }
$n = -1
foreach ($pedido in $env:NTZ_REGIOES -split ';') {
    $n++
    $nome, $rx, $ry, $rl, $ra, $x = $pedido -split ','
    $x = [double]::Parse($x, [Globalization.CultureInfo]::InvariantCulture)
    $tr = New-Object Windows.Graphics.Imaging.BitmapTransform
    $tr.ScaledWidth = [uint32]($dec.PixelWidth * $x); $tr.ScaledHeight = [uint32]($dec.PixelHeight * $x)
    $tr.InterpolationMode = [Windows.Graphics.Imaging.BitmapInterpolationMode]::Cubic
    $c = New-Object Windows.Graphics.Imaging.BitmapBounds
    $c.X = [uint32]([double]$rx * $x); $c.Y = [uint32]([double]$ry * $x); $c.Width = [uint32]([double]$rl * $x); $c.Height = [uint32]([double]$ra * $x)
    $tr.Bounds = $c
    $img = Esperar ($dec.GetSoftwareBitmapAsync([Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8, [Windows.Graphics.Imaging.BitmapAlphaMode]::Premultiplied, $tr, [Windows.Graphics.Imaging.ExifOrientationMode]::IgnoreExifOrientation, [Windows.Graphics.Imaging.ColorManagementMode]::DoNotColorManage)) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $r = Esperar ($ocr.RecognizeAsync($img)) ([Windows.Media.Ocr.OcrResult])
    foreach ($l in $r.Lines) { foreach ($p in $l.Words) { $b = $p.BoundingRect; "{0}`t{1}`t{2}" -f $n, [int]$b.X, $p.Text } }
}
$fluxo.Dispose()

