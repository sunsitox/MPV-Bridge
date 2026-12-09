# ▶ MPV Launcher

Aplicación de escritorio con interfaz gráfica para **reproducir y descargar videos** desde YouTube, Pornhub y cientos de sitios más. Construida con **Python + Tkinter** siguiendo el patrón **MVC** (Modelo-Vista-Controlador).

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20Windows-orange)

---

## ✨ Características

- 🎬 **Reproducción directa** de videos usando [mpv](https://mpv.io/) (soporta Flatpak y nativo).
<<<<<<< HEAD
- ⬇️ **Descarga de videos** con el mismo [yt-dlp](https://github.com/yt-dlp/yt-dlp) portátil que la reproducción, así que actualizarlo mejora las dos.
- 🎵 **Descarga de solo audio** (música) desde YouTube y el resto de sitios soportados, en **Opus** (máxima calidad, ideal para el móvil), **MP4/M4A** AAC o **MP3**. Se pide la pista que ya viene en ese códec cuando existe, así que no se recomprime ni se pierde calidad, y se incrustan **título, artista, álbum, número de pista, año, capítulos y carátula** cuando el sitio la ofrece.
- 📃 **Álbumes, listas y artistas**: antes de descargar, la app lee la lista, muestra las canciones con su duración y el total, y al confirmar guarda las pistas numeradas dentro de una carpeta con el nombre del álbum. Si pegas la página de un artista de YouTube Music (`music.youtube.com/@Artista`), reúne sus pestañas (Vídeos, En vivo, Shorts) y descarga el canal entero en una sola carpeta, con una numeración de corrido.
- 🛡️ **Bypass de Cloudflare** mediante `--impersonate chrome` (requiere `curl_cffi`).
- 🔄 **Actualización de yt-dlp** desde la propia app con el botón «↻ yt-dlp», verificando el SHA-256 contra el publicado antes de instalarlo.
- 🔍 **Estado del sistema y diagnóstico**: el botón «Estado» muestra si faltan mpv, yt-dlp, ffmpeg o Node/Deno/Bun (con enlace de instalación), y «Diagnóstico» permite copiar un resumen con las últimas líneas del registro (`mpv_launcher.log`, junto a la app).
- ⏭️ **Cola y lote**: pega varias URLs separadas por `;`, `,` o en líneas distintas y se descargan en orden, una tras otra.
- 🗂️ **Archivo de descargas**: opción «Saltar lo ya descargado» para no repetir pistas ya bajadas de listas y canales.
- 💾 **Ajustes e historial recordados**: calidad, formato, navegador, carpeta de destino y opciones se guardan entre sesiones; el historial permite recargar enlaces anteriores.
=======
- ⬇️ **Descarga de videos** con [yt-dlp](https://github.com/yt-dlp/yt-dlp) usando la API nativa de Python.
- 🛡️ **Bypass de Cloudflare** mediante `--impersonate chrome` (requiere `curl_cffi`).
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
- 🎨 **Interfaz oscura moderna** con tema personalizado y diseño responsive.
- 📊 **Barra de progreso en tiempo real** durante las descargas, con velocidad y tiempo restante.
- 🔔 **Notificaciones nativas** del escritorio al finalizar descargas.
- 📦 **Ejecutables standalone** para Linux y Windows (sin necesidad de instalar Python).
- 🍪 **Soporte de cookies** del navegador para videos con verificación de edad.
- 🎚️ **Selector de calidad**: 360p, 720p, 1080p, 1440p, 4K o máxima calidad de vídeo, y formato de audio (Opus, MP4/M4A o MP3); además, subtítulos opcionales incrustados en el vídeo descargado.

---

## 📋 Requisitos

### Windows

<<<<<<< HEAD
La carpeta `mpv/` incluida en el proyecto trae `mpv.exe` portátil (no requiere instalación ni Flatpak). yt-dlp y curl_cffi ya quedan empaquetados dentro del `.exe`.

> ADVERTENCIA: **Para YouTube hace falta además Node.js, Deno o Bun** (cualquiera de los tres vale; se recomienda Node.js LTS desde https://nodejs.org/ o, en Windows, `winget install OpenJS.NodeJS.LTS`). Sin eso, YouTube no entrega el video y la app muestra un aviso en vez del error técnico de yt-dlp. Solo hay que instalarlo una vez y reiniciar la app (el botón «Estado» lo vuelve a detectar con «Comprobar otra vez»).

Si usas las funciones de descarga (**VIDEO** o **AUDIO**), la app descarga automáticamente (una sola vez) un `ffmpeg.exe` portátil a una carpeta `ffmpeg/` junto al programa, solo si no detecta ffmpeg ya instalado en el sistema — necesario para unir video y audio en un solo archivo.
=======
**Ninguno.** La carpeta `mpv/` incluida en el proyecto trae `mpv.exe` portátil (no requiere instalación ni Flatpak). yt-dlp y curl_cffi ya quedan empaquetados dentro del `.exe`. Si usas la función **DESCARGAR VIDEO**, la app descarga automáticamente (una sola vez) un `ffmpeg.exe` portátil a una carpeta `ffmpeg/` junto al programa, solo si no detecta ffmpeg ya instalado en el sistema — necesario para unir video y audio en un solo archivo.
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)

### Linux — para ejecutar desde el código fuente

| Dependencia | Versión | Instalación |
|---|---|---|
| Python | 3.10+ | [python.org](https://www.python.org/) |
| yt-dlp | Última | `pip install yt-dlp` |
| curl_cffi | Última | `pip install curl_cffi` |
<<<<<<< HEAD
| mutagen | Última | `pip install mutagen` (carátula incrustada en Opus/M4A) |
| Node.js, Deno o Bun | Cualquiera de los tres | Node.js LTS desde https://nodejs.org/ (imprescindible para YouTube) |
=======
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
| mpv | Cualquier | `sudo apt install mpv` o `flatpak install flathub io.mpv.Mpv` |

### Para usar el ejecutable compilado

**Ninguno.** El ejecutable incluye todo lo necesario (Python, yt-dlp, curl_cffi, Tkinter). En Windows, mpv ya viene incluido en la carpeta `mpv/` junto al `.exe`; en Linux necesitas tener **mpv** instalado si quieres usar la función de reproducción.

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
pip install yt-dlp curl_cffi mutagen

# 4. Ejecutar la aplicación
python3 main.py
```

> En Windows, mientras la carpeta `mpv/` (incluida en este repo) esté junto a `main.py`, no hace falta instalar mpv por separado: la app la detecta sola.
