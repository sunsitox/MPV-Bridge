"""
Modelo: lógica de negocio para mpv y yt-dlp.
Versión para empaquetado (usa la API nativa de yt-dlp).
"""
import functools
import os
import sys
import shutil
import subprocess
import threading
import zipfile
import urllib.request

try:
    import yt_dlp
    from yt_dlp.networking.impersonate import ImpersonateTarget
    YTDLP_DISPONIBLE = True
except ImportError as e:
    YTDLP_DISPONIBLE = False
    print(f"[ERROR] Faltan dependencias: {e}")


@functools.lru_cache(maxsize=1)
def _impersonate_disponible():
    """True si curl_cffi carga de verdad (yt-dlp lo exige para --impersonate)."""
    try:
        import curl_cffi  # noqa: F401
        return True
    except Exception:
        return False


# URL de un build estático de ffmpeg para Windows (solo se usa si el
# sistema no tiene ffmpeg y hace falta fusionar video+audio al descargar).
FFMPEG_WIN_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"


def _es_windows():
    return os.name == "nt"


def _directorio_base():
    """Carpeta donde vive el ejecutable (o el script, si corre desde fuente)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def _ytdl_ejecutable():
    """Ruta al ejecutable de yt-dlp que mpv necesita (script ytdl_hook).

    mpv no usa el módulo Python: lanza un proceso `yt-dlp`. Si no está en el
    PATH (caso habitual al correr desde el código con un venv), YouTube y
    otros sitios fallan con "Failed to recognize file format"."""
    nombre = "yt-dlp.exe" if _es_windows() else "yt-dlp"
    candidatos = [
        os.path.join(_directorio_base(), nombre),
        os.path.join(os.path.dirname(os.path.abspath(sys.executable)), nombre),
    ]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidatos.append(os.path.join(meipass, nombre))
    for ruta in candidatos:
        if os.path.isfile(ruta):
            return ruta
    return shutil.which("yt-dlp")


class MPVModel:
    USER_AGENT = (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )

    @staticmethod
    def _mpv_portable_path():
        """Busca el mpv.exe incluido junto a la app (carpeta 'mpv/')."""
        candidato = os.path.join(_directorio_base(), "mpv", "mpv.exe")
        return candidato if os.path.isfile(candidato) else None

    @staticmethod
    def obtener_comando_base():
        if _es_windows():
            portable = MPVModel._mpv_portable_path()
            if portable:
                return [portable]
            mpv_en_path = shutil.which("mpv")
            if mpv_en_path:
                return [mpv_en_path]
            return None
        if shutil.which("flatpak"):
            return ["flatpak", "run", "io.mpv.Mpv"]
        if shutil.which("mpv"):
            return ["mpv"]
        return None

    def construir_comando(self, url, calidad, usar_cookies, navegador):
        comando = self.obtener_comando_base()
        if comando is None:
            return None
        if "720p" in calidad:
            comando.append('--ytdl-format=bestvideo[height<=720]+bestaudio/best[height<=720]/best')
        elif "1080p" in calidad:
            comando.append('--ytdl-format=bestvideo[height<=1080]+bestaudio/best[height<=1080]/best')
        comando.append(f'--user-agent={self.USER_AGENT}')
        ruta_ytdl = _ytdl_ejecutable()
        if ruta_ytdl:
            comando.append(f'--script-opts=ytdl_hook-ytdl_path={ruta_ytdl}')
        opciones_raw = []
        if usar_cookies:
            opciones_raw.append(f"cookies-from-browser={navegador.lower()}")
        if _impersonate_disponible():
            opciones_raw.append("impersonate=chrome")
        if opciones_raw:
            comando.append(f"--ytdl-raw-options={','.join(opciones_raw)}")
        comando.append(url)
        return comando

    def reproducir(self, url, calidad, usar_cookies, navegador, on_error_temprano):
        if _ytdl_ejecutable() is None and ("youtube.com" in url or "youtu.be" in url):
            return False, (
                "No se encontró el ejecutable 'yt-dlp' que mpv necesita para "
                "resolver los enlaces de YouTube.\n\n"
                "Instálalo con:  pip install yt-dlp\n"
                "o coloca yt-dlp.exe junto a la aplicación."
            )
        comando = self.construir_comando(url, calidad, usar_cookies, navegador)
        if comando is None:
            return False, "No se encontró Flatpak ni MPV nativo en tu sistema."
        try:
            proceso = subprocess.Popen(comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except Exception as e:
            return False, f"No se pudo iniciar el reproductor:\n{e}"
        threading.Thread(
            target=self._monitorear_proceso,
            args=(proceso, on_error_temprano),
            daemon=True,
        ).start()
        return True, None

    @staticmethod
    def _monitorear_proceso(proceso, on_error_temprano):
        try:
            _, stderr = proceso.communicate(timeout=8)
        except subprocess.TimeoutExpired:
            return
        if proceso.returncode != 0:
            mensaje = (stderr or b"").decode(errors="ignore").strip()
            ultimas_lineas = "\n".join(mensaje.splitlines()[-15:]) if mensaje else "(sin detalles)"
            on_error_temprano(ultimas_lineas)

    # ----------------------------------------------------------------------
    # FFMPEG (necesario para fusionar video+audio al descargar)
    # ----------------------------------------------------------------------
    @staticmethod
    def _ffmpeg_portable_dir():
        candidato = os.path.join(_directorio_base(), "ffmpeg")
        exe = os.path.join(candidato, "ffmpeg.exe" if _es_windows() else "ffmpeg")
        return candidato if os.path.isfile(exe) else None

    @staticmethod
    def asegurar_ffmpeg():
        """Devuelve la carpeta donde está ffmpeg, descargándolo si hace falta
        (solo en Windows, y solo la primera vez). Si no logra resolverlo,
        devuelve None y yt-dlp intentará usar el ffmpeg del sistema igual."""
        if shutil.which("ffmpeg"):
            return None  # ya está en el PATH, dejar que yt-dlp lo use directo
        portable = MPVModel._ffmpeg_portable_dir()
        if portable:
            return portable
        if not _es_windows():
            return None
        try:
            destino = os.path.join(_directorio_base(), "ffmpeg")
            os.makedirs(destino, exist_ok=True)
            zip_tmp = os.path.join(destino, "_ffmpeg_download.zip")
            print("[DEBUG] Descargando ffmpeg portátil (solo la primera vez)...")
            urllib.request.urlretrieve(FFMPEG_WIN_URL, zip_tmp)
            with zipfile.ZipFile(zip_tmp) as z:
                for nombre in z.namelist():
                    base = os.path.basename(nombre)
                    if base.lower() in ("ffmpeg.exe", "ffprobe.exe"):
                        with z.open(nombre) as origen, open(os.path.join(destino, base), "wb") as salida:
                            shutil.copyfileobj(origen, salida)
            os.remove(zip_tmp)
            if os.path.isfile(os.path.join(destino, "ffmpeg.exe")):
                return destino
        except Exception as e:
            print(f"[ERROR] No se pudo descargar ffmpeg automáticamente: {e}")
        return None

    # ----------------------------------------------------------------------
    # DESCARGA CON API NATIVA (compatible con PyInstaller)
    # ----------------------------------------------------------------------
    def descargar_video(self, url, calidad, usar_cookies, navegador,
                         carpeta_destino, on_iniciado, on_progreso, on_finalizado):
        if not YTDLP_DISPONIBLE:
            on_finalizado(False, "yt-dlp o curl_cffi no están disponibles en este empaquetado.")
            return False, None

        if not os.path.isdir(carpeta_destino):
            on_finalizado(False, f"La carpeta de destino no existe:\n{carpeta_destino}")
            return False, None

        if "720p" in calidad:
            formato = "bestvideo[height<=720]+bestaudio/best"
        elif "1080p" in calidad:
            formato = "bestvideo[height<=1080]+bestaudio/best"
        else:
            formato = "bestvideo+bestaudio/best"

        # CORRECCIÓN: Hook de progreso robusto que calcula el porcentaje por bytes
        def progress_hook(d):
            if d.get('status') == 'downloading':
                if not progress_hook.iniciado:
                    progress_hook.iniciado = True
                    on_iniciado()
                
                # Método 1: Calcular matemáticamente (el más fiable)
                total = d.get('total_bytes') or d.get('total_bytes_estimate')
                downloaded = d.get('downloaded_bytes')
                
                if total and downloaded and total > 0:
                    pct = (downloaded / total) * 100
                    on_progreso(pct)
                else:
                    # Método 2: Fallback a la cadena de texto si los bytes no están disponibles
                    pct_str = d.get('_percent_str', '0%').strip().replace('%', '').strip()
                    try:
                        on_progreso(float(pct_str))
                    except (ValueError, TypeError):
                        pass
                        
            elif d.get('status') == 'finished':
                if not progress_hook.iniciado:
                    progress_hook.iniciado = True
                    on_iniciado()
                on_progreso(100.0)
                
        progress_hook.iniciado = False

        ydl_opts = {
            'format': formato,
            'merge_output_format': 'mp4',
            'outtmpl': os.path.join(carpeta_destino, '%(title)s.%(ext)s'),
            'no_warnings': True,
            'noprogress': True,
            'quiet': True,
            'progress_hooks': [progress_hook],
        }
        # --impersonate necesita curl_cffi; si no carga (p. ej. en algunos
        # empaquetados) se descarga igual, solo sin ese bypass.
        if _impersonate_disponible():
            ydl_opts['impersonate'] = ImpersonateTarget(client='chrome')

        if usar_cookies:
            ydl_opts['cookiesfrombrowser'] = (navegador.lower(),)

        def run_download():
            try:
                carpeta_ffmpeg = self.asegurar_ffmpeg()
                if carpeta_ffmpeg:
                    ydl_opts['ffmpeg_location'] = carpeta_ffmpeg
                print(f"[DEBUG] Iniciando descarga de: {url}")
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                on_finalizado(True, "Descarga completada.")
            except Exception as e:
                import traceback
                error_msg = str(e)
                traceback.print_exc()
                if "403" in error_msg or "Forbidden" in error_msg:
                    error_msg += "\n\n⚠️ Bloqueo de Cloudflare (403)."
                elif "impersonate" in error_msg.lower() or "curl_cffi" in error_msg.lower():
                    error_msg += "\n\n⚠️ curl_cffi no está disponible en este empaquetado."
                on_finalizado(False, f"La descarga falló.\n\nDetalle:\n{error_msg}")

        threading.Thread(target=run_download, daemon=True).start()
        return True, None

    @staticmethod
    def cancelar_descarga(proceso):
        pass

    @staticmethod
    def enviar_notificacion_sistema(titulo, mensaje, urgencia="normal"):
        if not shutil.which("notify-send"):
            return False
        try:
            subprocess.run(
                ["notify-send", "-u", urgencia, "-a", "MPV Launcher", titulo, mensaje],
                check=True, timeout=3,
            )
            return True
        except Exception:
            return False