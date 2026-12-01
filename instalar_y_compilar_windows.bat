@echo off
title MPV Launcher - Instalacion y Compilacion (Windows)
color 0A

echo ==================================================
echo   MPV Launcher - Instalacion y Compilacion (Windows)
echo ==================================================

:: 1. Verificar que Python esté instalado
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python no esta instalado o no esta en el PATH.
    echo Por favor, instalalo desde python.org y marca "Add Python to PATH".
    pause
    exit /b 1
)

:: 2. Crear entorno virtual (si no existe)
if not exist ".venv" (
    echo [INFO] Creando entorno virtual '.venv'...
    python -m venv .venv
) else (
    echo [INFO] El entorno virtual '.venv' ya existe.
)

:: 3. Activar entorno virtual
echo [INFO] Activando entorno virtual...
call .venv\Scripts\activate.bat

:: 4. Actualizar pip
echo [INFO] Actualizando pip...
python -m pip install --upgrade pip --quiet

:: 5. Instalar dependencias clave
echo [INFO] Instalando dependencias (yt-dlp, curl_cffi, pyinstaller)...
pip install yt-dlp curl_cffi pyinstaller --quiet

:: 6. Compilar con PyInstaller
echo [INFO] Iniciando compilacion con PyInstaller (esto puede tardar unos segundos)...
pyinstaller --noconfirm --onefile --windowed ^
    --name "MPV_Launcher_Windows" ^
    --hidden-import yt_dlp ^
    --hidden-import curl_cffi ^
    --hidden-import curl_cffi.requests ^
    --hidden-import _cffi_backend ^
    --collect-all cffi ^
    --collect-all curl_cffi ^
    --collect-all yt_dlp ^
    main.py

:: 6b. Compilar yt-dlp portatil (mpv lo necesita para reproducir YouTube sin depender del PATH)
echo [INFO] Compilando yt-dlp portatil...
pyinstaller --noconfirm --onefile ^
    --name "yt-dlp" ^
    --hidden-import yt_dlp ^
    --hidden-import curl_cffi ^
    --hidden-import curl_cffi.requests ^
    --hidden-import _cffi_backend ^
    --collect-all cffi ^
    --collect-all curl_cffi ^
    --collect-all yt_dlp ^
    ytdlp_entry.py

:: 7. Copiar mpv portatil junto al .exe (para que reproducir funcione sin instalar nada)
if exist "mpv\mpv.exe" (
    echo [INFO] Copiando mpv portatil junto al ejecutable...
    if not exist "dist\mpv" mkdir "dist\mpv"
    xcopy /E /I /Y "mpv" "dist\mpv" >nul
) else (
    echo [AVISO] No se encontro la carpeta 'mpv\' con mpv.exe junto al proyecto.
    echo          El boton REPRODUCIR no funcionara a menos que mpv este instalado
    echo          y disponible en el PATH del sistema.
)

:: 8. Mensaje final
echo ==================================================
if exist "dist\MPV_Launcher_Windows.exe" (
    echo   ¡EXITO! El ejecutable se ha creado correctamente.
    echo   Ubicacion: %cd%\dist\MPV_Launcher_Windows.exe
    echo   IMPORTANTE: no muevas el .exe fuera de la carpeta 'dist',
    echo   ya que la carpeta 'mpv' y 'yt-dlp.exe' deben quedar siempre junto a el.
    echo   ffmpeg (necesario solo para descargar) se descarga solo,
    echo   una unica vez, la primera vez que uses "DESCARGAR VIDEO".
) else (
    echo   [ERROR] La compilacion fallo. Revisa los mensajes anteriores.
)
echo ==================================================
pause
