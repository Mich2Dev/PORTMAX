@echo off
title PORT-MAS v4.0 — Iniciando...
color 0B

echo.
echo  ==========================================
echo   PORT-MAS v4.0 ^| ARHIA Governed Edition
echo  ==========================================
echo.

:: Verificar que Docker esta corriendo
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo  [ERROR] Docker no esta corriendo.
    echo  Abre Docker Desktop y vuelve a ejecutar este archivo.
    echo.
    pause
    exit /b 1
)

echo  [1/3] Construyendo imagenes...
docker compose build --quiet
if %errorlevel% neq 0 (
    echo  [ERROR] Fallo el build. Revisa los logs arriba.
    pause
    exit /b 1
)

echo  [2/3] Levantando servicios...
docker compose up -d
if %errorlevel% neq 0 (
    echo  [ERROR] Fallo al levantar los contenedores.
    pause
    exit /b 1
)

echo  [3/3] Esperando que el backend este listo...
:wait_loop
timeout /t 3 /nobreak >nul
curl -s http://localhost:8080/health | find "ok" >nul 2>&1
if %errorlevel% neq 0 goto wait_loop

echo.
echo  ==========================================
echo   Sistema listo!
echo.
echo   Dashboard:  http://localhost:3000
echo   API Docs:   http://localhost:8080/docs
echo   Health:     http://localhost:8080/health
echo  ==========================================
echo.

:: Abrir el browser automaticamente
start http://localhost:3000

echo  Presiona cualquier tecla para VER los logs en vivo...
echo  (Cierra esta ventana para dejar el sistema corriendo en background)
echo.
pause >nul

docker compose logs -f

