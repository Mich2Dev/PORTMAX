@echo off
title PORT-MAS v4.0 — Exportando...
color 0B

echo.
echo  ==========================================
echo   PORT-MAS v4.0 ^| Exportar para compartir
echo  ==========================================
echo.

set "PROYECTO=%~dp0"
set "DESTINO=%~dp0..\PORT-MAS_v4.zip"

echo  Generando ZIP limpio...
echo  Destino: %DESTINO%
echo.

powershell -NoProfile -Command " ^
  $src = '%PROYECTO%'; ^
  $dst = '%DESTINO%'; ^
  if (Test-Path $dst) { Remove-Item $dst -Force }; ^
  $items = Get-ChildItem -Path $src -Recurse -File | Where-Object { ^
    $_.FullName -notmatch '__pycache__' -and ^
    $_.FullName -notmatch '\.pyc$' -and ^
    $_.FullName -notmatch '\.db$' -and ^
    $_.FullName -notmatch '\.db-journal$' -and ^
    $_.FullName -notmatch '\.pem$' -and ^
    $_.FullName -notmatch '\\logs\\' ^
  }; ^
  $tmpDir = Join-Path $env:TEMP 'portmas_export'; ^
  if (Test-Path $tmpDir) { Remove-Item $tmpDir -Recurse -Force }; ^
  foreach ($f in $items) { ^
    $rel = $f.FullName.Substring($src.Length); ^
    $target = Join-Path $tmpDir ('PORT-MAS' + '\' + $rel); ^
    $dir = Split-Path $target; ^
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }; ^
    Copy-Item $f.FullName $target ^
  }; ^
  Compress-Archive -Path (Join-Path $tmpDir 'PORT-MAS') -DestinationPath $dst -Force; ^
  Remove-Item $tmpDir -Recurse -Force; ^
  $sizeMB = [math]::Round((Get-Item $dst).Length / 1MB, 1); ^
  Write-Host ('OK — ' + $sizeMB + ' MB') ^
"

echo.
echo  ==========================================
echo   Archivo: PORT-MAS_v4.zip (carpeta padre)
echo.
echo   El receptor necesita:
echo   1. Docker Desktop instalado y corriendo
echo   2. Descomprimir el ZIP
echo   3. Doble click en START.bat
echo  ==========================================
echo.
pause
