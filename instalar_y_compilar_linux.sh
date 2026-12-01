#!/bin/bash

echo "=================================================="
echo "  MPV Launcher - Instalación y Compilación (Linux)"
echo "=================================================="

# 1. Verificar que Python 3 esté instalado
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python 3 no está instalado. Por favor, instálalo primero."
    exit 1
fi

# 2. Crear entorno virtual (si no existe)
if [ ! -d ".venv" ]; then
    echo "[INFO] Creando entorno virtual '.venv'..."
    python3 -m venv .venv
else
    echo "[INFO] El entorno virtual '.venv' ya existe."
fi

# 3. Activar entorno virtual
echo "[INFO] Activando entorno virtual..."
source .venv/bin/activate

# 4. Actualizar pip
echo "[INFO] Actualizando pip..."
pip install --upgrade pip --quiet

# 5. Instalar dependencias clave
echo "[INFO] Instalando dependencias (yt-dlp, curl_cffi, pyinstaller)..."
pip install yt-dlp curl_cffi pyinstaller --quiet

# 6. Compilar con PyInstaller
echo "[INFO] Iniciando compilación con PyInstaller (esto puede tardar unos segundos)..."
pyinstaller --noconfirm --onefile --windowed \
    --name "MPV_Launcher_Linux" \
    --hidden-import yt_dlp \
    --hidden-import curl_cffi \
    --hidden-import curl_cffi.requests \
    --collect-all curl_cffi \
    --collect-all yt_dlp \
    main.py

# 6b. Compilar yt-dlp portátil (mpv lo necesita para reproducir YouTube sin depender del PATH)
echo "[INFO] Compilando yt-dlp portátil..."
pyinstaller --noconfirm --onefile \
    --name "yt-dlp" \
    --hidden-import yt_dlp \
    --hidden-import curl_cffi \
    --hidden-import curl_cffi.requests \
    --collect-all curl_cffi \
    --collect-all yt_dlp \
    ytdlp_entry.py

# 7. Mensaje final
echo "=================================================="
if [ -f "dist/MPV_Launcher_Linux" ]; then
    echo "  ¡ÉXITO! El ejecutable se ha creado correctamente."
    echo "  Ubicación: $(pwd)/dist/MPV_Launcher_Linux"
    echo "  Puedes ejecutarlo con: ./dist/MPV_Launcher_Linux"
else
    echo "  [ERROR] La compilación falló. Revisa los mensajes anteriores."
fi
echo "=================================================="
