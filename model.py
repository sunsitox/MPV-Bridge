"""
Modelo: lógica de negocio para mpv y yt-dlp.

Reproducción y descarga usan el mismo ejecutable portátil de yt-dlp
(`yt-dlp.exe` junto a la app), de modo que actualizarlo afecta a las dos.
"""
import functools
import os
import sys
import shutil
import subprocess
import threading
import zipfile
import urllib.request

# Evita que el yt-dlp de consola abra una ventana negra al descargar.
_SIN_CONSOLA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


@functools.lru_cache(maxsize=1)
def _impersonate_disponible():
    """True si curl_cffi carga de verdad (yt-dlp lo exige para --impersonate)."""
    try:
        import curl_cffi  # noqa: F401
        return True
    except Exception:
        return False


@functools.lru_cache(maxsize=1)
def _runtime_js():
    """Runtime de JavaScript que yt-dlp exige para resolver YouTube."""
    for nombre in ("deno", "node", "bun"):
        if shutil.which(nombre):
            return nombre
    return None


_MENSAJE_SIN_RUNTIME = (
    "Para los videos de YouTube hace falta tener instalado Node.js, "
    "Deno o Bun (cualquiera de los tres vale).\n\n"
    "Sin eso, YouTube no entrega el video y yt-dlp falla con el error "
    'técnico "Requested format is not available".\n\n'
    "Instala Node.js desde https://nodejs.org/ (opción recomendada), "
    "reinicia la app y vuelve a intentarlo."
)


def _es_youtube(url):
    url = (url or "").lower()
    return "youtube.com" in url or "youtu.be" in url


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
    """Ruta al ejecutable de yt-dlp que usa mpv y también la descarga.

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


class Descarga:
    """Proceso de yt-dlp en curso, cancelable desde otro hilo."""

    def __init__(self):
        self.proceso = None
        self.cancelada = threading.Event()

    def cancelar(self):
        self.cancelada.set()
        proceso = self.proceso
        if proceso is not None and proceso.poll() is None:
            try:
                proceso.terminate()
            except OSError:
                pass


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

    def construir_comando(self, url, calidad, usar_cookies, navegador, subtitulos=True):
        comando = self.obtener_comando_base()
        if comando is None:
            return None
        if "720p" in calidad:
            comando.append('--ytdl-format=bestvideo[height<=720]+bestaudio/best[height<=720]/best')
        elif "1080p" in calidad:
            comando.append('--ytdl-format=bestvideo[height<=1080]+bestaudio/best[height<=1080]/best')
        # hwdec: usa la GPU si puede; slang+fallback: autoselecciona
        # subtítulos en español (luego inglés) cuando el video los trae.
        comando += [
            f'--user-agent={self.USER_AGENT}',
            '--hwdec=auto-safe',
            '--slang=es,es-ES,es-419,en',
            '--subs-fallback=yes',
        ]
        if not subtitulos:
            comando.append('--sid=no')
        ruta_ytdl = _ytdl_ejecutable()
        if ruta_ytdl:
            comando.append(f'--script-opts=ytdl_hook-ytdl_path={ruta_ytdl}')
        opciones_raw = []
        if usar_cookies:
            opciones_raw.append(f"cookies-from-browser={navegador.lower()}")
        if _impersonate_disponible():
            opciones_raw.append("impersonate=chrome")
        runtime = _runtime_js()
        if runtime:
            opciones_raw.append(f"js-runtimes={runtime}")
        if opciones_raw:
            comando.append(f"--ytdl-raw-options={','.join(opciones_raw)}")
        comando.append(url)
        return comando

    def reproducir(self, url, calidad, usar_cookies, navegador, on_error_temprano,
                   subtitulos=True):
        if _es_youtube(url):
            if _ytdl_ejecutable() is None:
                return False, (
                    "No se encontró el ejecutable 'yt-dlp' que mpv necesita para "
                    "resolver los enlaces de YouTube.\n\n"
                    "Instálalo con:  pip install yt-dlp\n"
                    "o coloca yt-dlp.exe junto a la aplicación."
                )
            if _runtime_js() is None:
                return False, _MENSAJE_SIN_RUNTIME
        comando = self.construir_comando(url, calidad, usar_cookies, navegador, subtitulos)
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
    # DESCARGA (con el mismo yt-dlp.exe que la reproducción)
    # ----------------------------------------------------------------------
    @staticmethod
    def _comando_descarga(exe, url, formato, carpeta_destino, usar_cookies,
                          navegador, carpeta_ffmpeg=None):
        comando = [
            exe, "--newline", "--no-colors", "--progress",
            "--progress-template",
            # Formato estable que leemos línea a línea más abajo.
            "download:PROGRESO %(progress.downloaded_bytes)s "
            "%(progress.total_bytes)s %(progress._percent_str)s",
            "-f", formato,
            "--merge-output-format", "mp4",
            "-o", os.path.join(carpeta_destino, "%(title)s.%(ext)s"),
        ]
        if carpeta_ffmpeg:
            comando += ["--ffmpeg-location", carpeta_ffmpeg]
        if usar_cookies:
            comando += ["--cookies-from-browser", navegador.lower()]
        if _impersonate_disponible():
            comando += ["--impersonate", "chrome"]
        runtime = _runtime_js()
        if runtime:
            comando += ["--js-runtimes", runtime]
        comando.append(url)
        return comando

    def descargar_video(self, url, calidad, usar_cookies, navegador,
                        carpeta_destino, on_iniciado, on_progreso, on_finalizado,
                        on_cancelada=None):
        """Lanza yt-dlp en segundo plano. Devuelve (True, Descarga) o un error.

        Los fallos previos se devuelven como mensaje (el controlador los
        muestra una sola vez); on_finalizado se reserva al resultado real."""
        exe = _ytdl_ejecutable()
        if exe is None:
            return False, (
                "No se encontró el ejecutable de yt-dlp.\n\n"
                "Coloca yt-dlp.exe junto a la aplicación o pulsa «↻ yt-dlp»."
            )
        if not os.path.isdir(carpeta_destino):
            return False, f"La carpeta de destino no existe:\n{carpeta_destino}"
        if _es_youtube(url) and _runtime_js() is None:
            return False, _MENSAJE_SIN_RUNTIME

        if "720p" in calidad:
            formato = "bestvideo[height<=720]+bestaudio/best[height<=720]/best"
        elif "1080p" in calidad:
            formato = "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best"
        else:
            formato = "bestvideo+bestaudio/best"

        descarga = Descarga()

        def avisar_cancelada():
            if on_cancelada is not None:
                on_cancelada()

        def trabajo():
            carpeta_ffmpeg = self.asegurar_ffmpeg()
            if descarga.cancelada.is_set():
                avisar_cancelada()
                return
            comando = self._comando_descarga(
                exe, url, formato, carpeta_destino, usar_cookies, navegador,
                carpeta_ffmpeg)

            entorno = dict(os.environ, PYTHONIOENCODING="utf-8")
            try:
                proceso = subprocess.Popen(
                    comando, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    env=entorno, creationflags=_SIN_CONSOLA)
            except Exception as e:
                on_finalizado(False, f"No se pudo iniciar yt-dlp:\n{e}")
                return
            descarga.proceso = proceso
            if descarga.cancelada.is_set():
                proceso.terminate()
            self._seguir_descarga(
                descarga, on_iniciado, on_progreso, on_finalizado, avisar_cancelada)

        threading.Thread(target=trabajo, daemon=True).start()
        return True, descarga

    @staticmethod
    def _porcentaje_de_progreso(linea):
        """Saca el porcentaje de 'PROGRESO <bytes> <total> <pct>'."""
        partes = linea.split()
        if len(partes) >= 4:
            descargado, total = partes[1], partes[2]
            if descargado.isdigit() and total.isdigit() and int(total) > 0:
                return int(descargado) * 100 / int(total)
        try:
            return float(partes[-1].rstrip("%"))
        except (ValueError, IndexError):
            return None

    @staticmethod
    def _seguir_descarga(descarga, on_iniciado, on_progreso, on_finalizado,
                         avisar_cancelada):
        proceso = descarga.proceso
        iniciado = False
        detalles = []
        for cruda in proceso.stdout:
            linea = cruda.decode("utf-8", "replace").rstrip()
            if linea.startswith("PROGRESO "):
                if not iniciado:
                    iniciado = True
                    on_iniciado()
                porcentaje = MPVModel._porcentaje_de_progreso(linea)
                if porcentaje is not None:
                    on_progreso(porcentaje)
            elif linea:
                detalles.append(linea)
                del detalles[:-8]
        codigo = proceso.wait()

        if descarga.cancelada.is_set():
            avisar_cancelada()
        elif codigo == 0:
            on_finalizado(True, "Descarga completada.")
        else:
            detalle = "\n".join(detalles) or "(sin detalles)"
            if "403" in detalle or "Forbidden" in detalle:
                detalle += "\n\n⚠️ Bloqueo de Cloudflare (403)."
            on_finalizado(False, f"La descarga falló.\n\nDetalle:\n{detalle}")

    @staticmethod
    def cancelar_descarga(descarga):
        if descarga is not None:
            descarga.cancelar()

    # ----------------------------------------------------------------------
    # ACTUALIZACIÓN DEL yt-dlp OFICIAL (binario publicado en GitHub)
    # ----------------------------------------------------------------------
    YTDLP_RELEASES = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/"

    @staticmethod
    def _asset_ytdlp():
        if _es_windows():
            return "yt-dlp.exe"
        if sys.platform == "darwin":
            return "yt-dlp_macos"
        return "yt-dlp_linux"

    def actualizar_ytdlp(self, on_progreso=None):
        """Descarga el yt-dlp oficial junto a la app. Devuelve (ok, mensaje)."""
        nombre_local = "yt-dlp.exe" if _es_windows() else "yt-dlp"
        destino = os.path.join(_directorio_base(), nombre_local)
        temporal = destino + ".nuevo"
        url = self.YTDLP_RELEASES + self._asset_ytdlp()
        descargado = 0
        try:
            peticion = urllib.request.Request(
                url, headers={"User-Agent": self.USER_AGENT})
            with urllib.request.urlopen(peticion, timeout=30) as respuesta, \
                    open(temporal, "wb") as salida:
                total = int(respuesta.headers.get("Content-Length") or 0)
                ultimo_pct = -1
                while True:
                    bloque = respuesta.read(64 * 1024)
                    if not bloque:
                        break
                    salida.write(bloque)
                    descargado += len(bloque)
                    if on_progreso is not None and total:
                        pct = min(100, int(descargado * 100 / total))
                        if pct != ultimo_pct:
                            ultimo_pct = pct
                            on_progreso(pct)
            if total and descargado != total:
                raise IOError(f"Descarga incompleta ({descargado} de {total} bytes).")
            if descargado < 1024 * 1024:
                raise IOError("El archivo descargado es demasiado pequeño; "
                              "no parece el ejecutable de yt-dlp.")
        except Exception as e:
            self._borrar_si_existe(temporal)
            return False, f"No se pudo descargar yt-dlp:\n{e}"

        try:
            os.replace(temporal, destino)
        except OSError as e:
            self._borrar_si_existe(temporal)
            return False, (
                "No se pudo reemplazar yt-dlp porque está en uso.\n\n"
                "Cierra mpv si está reproduciendo algo y vuelve a intentarlo.\n\n"
                f"Detalle: {e}"
            )

        if not _es_windows():
            try:
                os.chmod(destino, 0o755)
            except OSError:
                pass

        version = ""
        try:
            salida = subprocess.run(
                [destino, "--version"], capture_output=True, text=True, timeout=30)
            if salida.returncode == 0 and salida.stdout.strip():
                version = salida.stdout.strip().splitlines()[0]
        except Exception:
            pass
        detalle = f" (versión {version})" if version else ""
        return True, f"yt-dlp actualizado{detalle}. Se usa al reproducir y al descargar."

    @staticmethod
    def _borrar_si_existe(ruta):
        try:
            if os.path.isfile(ruta):
                os.remove(ruta)
        except OSError:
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
