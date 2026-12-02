# ▶ MPV Launcher

Aplicación de escritorio con interfaz gráfica para **reproducir y descargar videos** desde YouTube, Pornhub y cientos de sitios más. Construida con **Python + Tkinter** siguiendo el patrón **MVC** (Modelo-Vista-Controlador).

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20Windows-orange)

---

## ✨ Características

- 🎬 **Reproducción directa** de videos usando [mpv](https://mpv.io/) (soporta Flatpak y nativo).
- ⬇️ **Descarga de videos** con el mismo [yt-dlp](https://github.com/yt-dlp/yt-dlp) portátil que la reproducción, así que actualizarlo mejora las dos.
- 🛡️ **Bypass de Cloudflare** mediante `--impersonate chrome` (requiere `curl_cffi`).
- 🔄 **Actualización de yt-dlp** desde la propia app con el botón «↻ yt-dlp», sin reinstalar nada.
- 🎨 **Interfaz oscura moderna** con tema personalizado y diseño responsive.
- 📊 **Barra de progreso en tiempo real** durante las descargas.
- 🔔 **Notificaciones nativas** del escritorio al finalizar descargas.
- 📦 **Ejecutables standalone** para Linux y Windows (sin necesidad de instalar Python).
- 🍪 **Soporte de cookies** del navegador para videos con verificación de edad.
- 🎚️ **Selector de calidad**: 720p, 1080p o máxima calidad.

---

## 📋 Requisitos

### Windows

La carpeta `mpv/` incluida en el proyecto trae `mpv.exe` portátil (no requiere instalación ni Flatpak). yt-dlp y curl_cffi ya quedan empaquetados dentro del `.exe`.

> ADVERTENCIA: **Para YouTube hace falta además Node.js, Deno o Bun** (cualquiera de los tres vale; se recomienda Node.js LTS desde https://nodejs.org/). Sin eso, YouTube no entrega el video y la app muestra un aviso en vez del error técnico de yt-dlp. Solo hay que instalarlo una vez y reiniciar la app.

Si usas la función **DESCARGAR VIDEO**, la app descarga automáticamente (una sola vez) un `ffmpeg.exe` portátil a una carpeta `ffmpeg/` junto al programa, solo si no detecta ffmpeg ya instalado en el sistema — necesario para unir video y audio en un solo archivo.

### Linux — para ejecutar desde el código fuente

| Dependencia | Versión | Instalación |
|---|---|---|
| Python | 3.10+ | [python.org](https://www.python.org/) |
| yt-dlp | Última | `pip install yt-dlp` |
| curl_cffi | Última | `pip install curl_cffi` |
| Node.js, Deno o Bun | Cualquiera de los tres | Node.js LTS desde https://nodejs.org/ (imprescindible para YouTube) |
| mpv | Cualquier | `sudo apt install mpv` o `flatpak install flathub io.mpv.Mpv` |

### Para usar el ejecutable compilado

El ejecutable incluye casi todo lo necesario (Python, yt-dlp, curl_cffi, Tkinter). En Windows, mpv ya viene incluido en la carpeta `mpv/` junto al `.exe`; en Linux necesitas tener **mpv** instalado si quieres usar la función de reproducción.

> ADVERTENCIA: **Para YouTube instala además Node.js, Deno o Bun** (recomendado: Node.js LTS desde https://nodejs.org/). Sin eso, la reproducción y la descarga de YouTube muestran un aviso en vez del error técnico de yt-dlp.

---

## 🚀 Instalación rápida

### Opción A: Ejecutable compilado (recomendado)

Descarga el ejecutable correspondiente a tu sistema operativo desde la sección [Releases](../../releases) y ejecútalo directamente.

- **Linux:** `./MPV_Launcher_Linux`
- **Windows:** Doble clic en `MPV_Launcher_Windows.exe` (mantén junto a él la carpeta `mpv/` y `yt-dlp.exe`; no muevas el `.exe` solo, mpv los necesita para reproducir YouTube)

### Opción B: Desde el código fuente

```bash
# 1. Clonar el repositorio
git clone https://github.com/tu-usuario/mpv_launcher.git
cd mpv_launcher

# 2. Crear y activar entorno virtual
python3 -m venv .venv
source .venv/bin/activate        # Linux
# .venv\Scripts\activate         # Windows

# 3. Instalar dependencias
pip install yt-dlp curl_cffi

# 4. Ejecutar la aplicación
python3 main.py
```

> En Windows, mientras la carpeta `mpv/` (incluida en este repo) esté junto a `main.py`, no hace falta instalar mpv por separado: la app la detecta sola.
