"""
Modelo: lógica de negocio para mpv y yt-dlp.
Versión para empaquetado (usa la API nativa de yt-dlp).
"""
import datetime
import functools
import hashlib
import json
import os
import re
import sys
import shutil
import subprocess
import tempfile
import threading
import webbrowser
import zipfile
import urllib.request

try:
    import yt_dlp
    from yt_dlp.networking.impersonate import ImpersonateTarget
    YTDLP_DISPONIBLE = True
except ImportError as e:
    YTDLP_DISPONIBLE = False
    print(f"[ERROR] Faltan dependencias: {e}")

# Marcas de que una pista sí llegó a descargarse. Yt-dlp devuelve código de
# error si UNA entrada falla aunque baje todas las demás, así que con esto se
# distingue «falló todo» de «fallaron algunas».
_MARCAS_DESCARGA_OK = (
    "[ExtractAudio] Destination:",
    "[Merger]",
    "[EmbedThumbnail]",
    "[Metadata]",
    "has already been downloaded",
)

# Líneas de error que se guardan para contarlas y poder explicar el fallo.
_MAX_ERRORES = 12
_MAX_ERRORES_EN_AVISO = 4


def _resumen_errores(errores):
    """Lista corta (una viñeta por fallo) para el aviso al usuario."""
    vinetas = []
    for linea in errores:
        texto = linea.split("ERROR:", 1)[-1].strip()
        vinetas.append(f"• {texto}")
    if len(vinetas) > _MAX_ERRORES_EN_AVISO:
        sobran = len(vinetas) - (_MAX_ERRORES_EN_AVISO - 1)
        vinetas = vinetas[:_MAX_ERRORES_EN_AVISO - 1] + [f"• …y {sobran} más"]
    return "\n".join(vinetas)


@functools.lru_cache(maxsize=1)
def _impersonate_disponible():
    """True si el yt-dlp que usa mpv acepta --impersonate.

    Se pregunta al ejecutable real (no al módulo Python): el yt-dlp portátil
    puede venir sin curl_cffi y, si se le pasa la opción, aborta la
    reproducción con 'Impersonate target "chrome" is not available'.
    """
    ejecutable = _ytdl_ejecutable()
    if ejecutable is None:
        return False
    try:
        resultado = subprocess.run(
            [ejecutable, "--list-impersonate-targets"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=30, creationflags=_SIN_CONSOLA,
        )
    except Exception:
        return False
    salida = (resultado.stdout or b"").decode(errors="ignore")
    return "curl_cffi" in salida and "(unavailable)" not in salida


<<<<<<< HEAD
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
    "Instala Node.js LTS desde https://nodejs.org/ o, en Windows, con: "
    "winget install OpenJS.NodeJS.LTS\n\n"
    "Después reinicia la app y, si quieres, pulsa «Estado» y "
    "«Comprobar otra vez» para ver si ya lo detecta."
)


def refrescar_runtime_js():
    """Olvida el runtime detectado antes (para re-detectar tras instalarlo)."""
    _runtime_js.cache_clear()


def _es_youtube(url):
    url = (url or "").lower()
    return "youtube.com" in url or "youtu.be" in url


def extraer_urls(texto):
    """Todas las URLs de un texto (una por línea, o separadas por ;/,)."""
    if not texto:
        return []
    urls = []
    for url in re.findall(r"https?://[^\s,;<>\"']+", texto):
        url = url.rstrip(")]")
        if url not in urls:
            urls.append(url)
    return urls


# Orden de preferencia al elegir la pista que mpv muestra al arrancar: mpv
# usa la primera pista externa que recibe, así que se pasan en este orden.
_PREFERENCIA_SUBTITULOS = ("es", "es-ES", "es-419", "en", "en-orig")


def _orden_subtitulos(ruta):
    """Clave para ordenar los .srt por idioma preferido (español, luego inglés)."""
    partes = os.path.basename(ruta).rsplit(".", 2)
    idioma = partes[1] if len(partes) == 3 else ""
    if idioma in _PREFERENCIA_SUBTITULOS:
        return (_PREFERENCIA_SUBTITULOS.index(idioma), idioma)
    return (len(_PREFERENCIA_SUBTITULOS), idioma)


def _duracion_texto(segundos):
    """'3:45' o '1:02:03' a partir de un número de segundos ('' si no hay)."""
    try:
        total = int(segundos)
    except (TypeError, ValueError):
        return ""
    if total <= 0:
        return ""
    horas, resto = divmod(total, 3600)
    minutos, segs = divmod(resto, 60)
    if horas:
        return f"{horas}:{minutos:02d}:{segs:02d}"
    return f"{minutos}:{segs:02d}"


_CARACTERES_INVALIDOS = '<>:"/\\|?*'


_SUFIJO_TOPIC = re.compile(r"\s*-\s*Topic$", re.IGNORECASE)


def _sin_topic(nombre):
    """Quita «- Topic» del nombre de los canales automáticos de música."""
    limpio = _SUFIJO_TOPIC.sub("", (nombre or "").strip()).strip()
    return limpio or (nombre or "").strip()


def _nombre_seguro(nombre):
    """Nombre de carpeta válido en cualquier sistema (sin / : ? * etc.)."""
    limpio = "".join(
        " " if caracter in _CARACTERES_INVALIDOS or ord(caracter) < 32 else caracter
        for caracter in (nombre or "")
    )
    limpio = " ".join(limpio.split()).strip().rstrip(". ")
    return limpio[:120].strip() or "Album"


def _carpeta_subtitulos():
    """Carpeta temporal donde se guardan los .srt de la reproducción actual."""
    carpeta = os.path.join(tempfile.gettempdir(), "MPV_Bridge_subs")
    shutil.rmtree(carpeta, ignore_errors=True)
    try:
        os.makedirs(carpeta, exist_ok=True)
    except OSError:
        return None
    return carpeta


=======
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
# URL de un build estático de ffmpeg para Windows (solo se usa si el
# sistema no tiene ffmpeg y hace falta fusionar video+audio al descargar).
# gyan.dev publica el .sha256 junto al ZIP, y se verifica antes de usarlo.
FFMPEG_WIN_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
FFMPEG_WIN_SHA_URL = FFMPEG_WIN_URL + ".sha256"

# Configuración guardada entre sesiones (junto a la app).
_DEFECTOS_CONFIG = {
    "calidad": "720p (Recomendado para Audios)",
    "formato_audio": "Opus",
    "navegador": "Brave",
    "usar_cookies": False,
    "subtitulos": True,
    "subtitulos_descarga": False,
    "usar_archivo": False,
    "carpeta_destino": "",
}

_MAX_HISTORIAL = 100


def _ruta_datos(nombre):
    """Ruta de un archivo de datos (config, historial, log) junto a la app."""
    return os.path.join(_directorio_base(), nombre)


def _leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8") as archivo:
            return json.load(archivo)
    except (OSError, ValueError):
        return None


def _escribir_json(ruta, datos):
    try:
        temporal = ruta + ".tmp"
        with open(temporal, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, ensure_ascii=False, indent=2)
        os.replace(temporal, ruta)
    except OSError:
        pass


def cargar_config():
    """Configuración guardada (calidad, carpeta, formato, etc.)."""
    config = dict(_DEFECTOS_CONFIG)
    datos = _leer_json(_ruta_datos("mpv_launcher_config.json"))
    if isinstance(datos, dict):
        for clave in _DEFECTOS_CONFIG:
            if clave in datos:
                config[clave] = datos[clave]
    return config


def guardar_config(config):
    """Guarda la configuración actual para la próxima sesión."""
    _escribir_json(_ruta_datos("mpv_launcher_config.json"), config)


def leer_historial():
    """Últimas descargas/reproducciones (listas de dicts, la más reciente
    primero). Cada entrada: url, tipo, carpeta, titulo, fecha."""
    datos = _leer_json(_ruta_datos("mpv_launcher_historial.json"))
    return datos if isinstance(datos, list) else []


def agregar_historial(url, tipo, carpeta, titulo=""):
    """Añade una entrada al historial (lo más reciente queda primero)."""
    if not url:
        return
    historial = [e for e in leer_historial() if e.get("url") != url]
    historial.insert(0, {
        "url": url,
        "tipo": tipo or "",
        "carpeta": carpeta or "",
        "titulo": titulo or "",
        "fecha": datetime.datetime.now().isoformat(timespec="seconds"),
    })
    _escribir_json(_ruta_datos("mpv_launcher_historial.json"),
                   historial[:_MAX_HISTORIAL])


def limpiar_historial():
    _escribir_json(_ruta_datos("mpv_launcher_historial.json"), [])


# ----------------------------------------------------------------------
# REGISTRO Y DIAGNÓSTICO
# ----------------------------------------------------------------------
_lock_log = threading.Lock()
_MAX_LOG_BYTES = 2 * 1024 * 1024


def _ruta_log():
    return _ruta_datos("mpv_launcher.log")


def registrar_log(mensaje):
    """Añade una línea al registro (mpv_launcher.log junto a la app)."""
    try:
        ruta = _ruta_log()
        with _lock_log:
            if os.path.isfile(ruta) and os.path.getsize(ruta) > _MAX_LOG_BYTES:
                os.replace(ruta, ruta + ".1")
            with open(ruta, "a", encoding="utf-8") as archivo:
                archivo.write(
                    f"[{datetime.datetime.now().isoformat(timespec='seconds')}] "
                    f"{mensaje}\n")
    except OSError:
        pass


def _sha256_archivo(ruta):
    digest = hashlib.sha256()
    with open(ruta, "rb") as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b""):
            digest.update(bloque)
    return digest.hexdigest()


def _descargar_a_archivo(url, destino, on_progreso=None, tiempo_espera=120,
                         user_agent=None):
    """Descarga un archivo calculando su SHA-256. Devuelve el hash."""
    peticion = urllib.request.Request(
        url, headers={"User-Agent": user_agent or "MPV-Launcher"})
    digest = hashlib.sha256()
    descargado = 0
    with urllib.request.urlopen(peticion, timeout=tiempo_espera) as respuesta, \
            open(destino, "wb") as salida:
        total = int(respuesta.headers.get("Content-Length") or 0)
        ultimo_pct = -1
        while True:
            bloque = respuesta.read(64 * 1024)
            if not bloque:
                break
            salida.write(bloque)
            digest.update(bloque)
            descargado += len(bloque)
            if on_progreso is not None and total:
                pct = min(100, int(descargado * 100 / total))
                if pct != ultimo_pct:
                    ultimo_pct = pct
                    on_progreso(pct)
    if total and descargado != total:
        raise IOError(f"Descarga incompleta ({descargado} de {total} bytes).")
    return digest.hexdigest()


def _sha256_publicado(url_sha, nombre=None):
    """Lee un .sha256 publicado (gyan.dev o GitHub) y devuelve el hash.

    Acepta tanto un archivo con solo el hash como un SHA2-256SUMS con
    varias líneas «hash  nombre». Si no se puede leer, devuelve None.
    """
    try:
        peticion = urllib.request.Request(url_sha, headers={"User-Agent": "MPV-Launcher"})
        with urllib.request.urlopen(peticion, timeout=30) as respuesta:
            texto = respuesta.read(1024 * 1024).decode("utf-8", "replace")
    except Exception:
        return None
    for linea in texto.splitlines():
        partes = linea.split()
        if not partes or not re.fullmatch(r"[0-9a-fA-F]{64}", partes[0]):
            continue
        if nombre is None:
            return partes[0].lower()
        if len(partes) > 1 and partes[-1].lstrip("*") == nombre:
            return partes[0].lower()
    return None


def _version_ejecutable(ruta, argumentos=("--version",)):
    """Primera línea de la versión de un ejecutable ('' si no responde)."""
    if not ruta:
        return ""
    try:
        resultado = subprocess.run(
            [ruta, *argumentos], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=10, creationflags=_SIN_CONSOLA)
    except Exception:
        return ""
    if resultado.returncode != 0:
        return ""
    salida = (resultado.stdout or b"").decode("utf-8", "replace").strip()
    return salida.splitlines()[0] if salida else ""


def estado_sistema():
    """Lista de dependencias (mpv, yt-dlp, ffmpeg, runtime JS) y su estado."""
    elementos = []
    yt = _ytdl_ejecutable()
    version_yt = _version_ejecutable(yt) if yt else ""
    elementos.append({
        "nombre": "yt-dlp",
        "estado": "Listo" if yt else "Falta",
        "detalle": (f"{yt} ({version_yt})" if yt else
                    "Coloca yt-dlp.exe junto a la app o usa «↻ yt-dlp»."),
        "accion": None,
    })
    comando_mpv = MPVModel.obtener_comando_base()
    elementos.append({
        "nombre": "mpv",
        "estado": "Listo" if comando_mpv else "Falta",
        "detalle": (comando_mpv[0] if comando_mpv else
                    "Acompaña en la carpeta mpv/ o instálalo en el sistema."),
        "accion": None,
    })
    ffmpeg = shutil.which("ffmpeg") or (
        os.path.join(MPVModel._ffmpeg_portable_dir() or "", "ffmpeg.exe")
        if MPVModel._ffmpeg_portable_dir() else None)
    elementos.append({
        "nombre": "ffmpeg",
        "estado": "Listo" if ffmpeg else "Se baja solo",
        "detalle": (ffmpeg if ffmpeg else
                    "Se descarga automáticamente la primera vez que descargas."),
        "accion": None,
    })
    runtime = _runtime_js()
    if runtime:
        version_rt = _version_ejecutable(runtime)
        elementos.append({
            "nombre": "Node/Deno/Bun",
            "estado": "Listo",
            "detalle": f"{runtime} ({version_rt})" if version_rt else runtime,
            "accion": None,
        })
    else:
        elementos.append({
            "nombre": "Node/Deno/Bun",
            "estado": "Falta",
            "detalle": "YouTube lo necesita para entregar el video.",
            "accion": "https://nodejs.org/",
        })
    elementos.append({
        "nombre": "curl_cffi (--impersonate)",
        "estado": "Listo" if _impersonate_disponible() else "No disponible",
        "detalle": ("Sitios con Cloudflare: OK." if _impersonate_disponible()
                    else "Los sitios protegidos por Cloudflare pueden fallar."),
        "accion": None,
    })
    return elementos


def obtener_diagnostico():
    """Texto de diagnóstico (sistema, rutas, versiones y últimas líneas del
    registro) para copiar y pegar si algo no funciona."""
    lineas = [
        "=== Diagnóstico de MPV Launcher ===",
        f"Fecha: {datetime.datetime.now().isoformat(timespec='seconds')}",
        f"Sistema: {sys.platform} · Python {sys.version.split()[0]}",
        f"Carpeta de la app: {_directorio_base()}",
        f"yt-dlp: {_ytdl_ejecutable() or 'NO ENCONTRADO'}",
        f"Runtime JS: {_runtime_js() or 'NO ENCONTRADO (falta Node/Deno/Bun)'}",
        "",
        "=== Registro (últimas líneas) ===",
    ]
    try:
        with open(_ruta_log(), encoding="utf-8") as archivo:
            texto = archivo.read()
        lineas.append("\n".join(texto.splitlines()[-40:]) or "(vacío)")
    except OSError:
        lineas.append("(sin registro todavía)")
    return "\n".join(lineas)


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

<<<<<<< HEAD
    @staticmethod
    def _ruta_uosc():
        """Carpeta del script uosc si viene junto a mpv (interfaz moderna)."""
        carpeta = os.path.join(_directorio_base(), "mpv", "scripts", "uosc")
        if os.path.isfile(os.path.join(carpeta, "main.lua")):
            return carpeta
        return None

    def _opciones_interfaz(self):
        """Interfaz del reproductor: uosc (tipo web) o el OSC clásico de mpv.

        uosc dibuja una barra flotante con botones, tiempos, volumen lateral,
        menú de subtítulos/velocidad y la línea de tiempo fina; su propio OSD
        sustituye al de mpv, así que se desactiva este último.
        """
        uosc = self._ruta_uosc()
        if uosc is None:
            # Sin uosc: OSC clásico y el título del video al empezar.
            return ["--osc=yes", "--osd-playing-msg=${media-title}"]
        opciones = [
            "--osc=no",
            "--osd-bar=no",
            f"--script={uosc}",
            "--script-opts=uosc-timeline_style=line,uosc-timeline_size=44,"
            "uosc-timeline_persistency=paused,uosc-volume=right",
        ]
        fuentes = os.path.join(_directorio_base(), "mpv", "fonts")
        if os.path.isdir(fuentes):
            opciones.append(f"--sub-fonts-dir={fuentes}")
        return opciones

    def construir_comando(self, url, calidad, usar_cookies, navegador,
                          subtitulos=True, archivos_subtitulos=None):
=======
    def construir_comando(self, url, calidad, usar_cookies, navegador):
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
        comando = self.obtener_comando_base()
        if comando is None:
            return None
        if "360p" in calidad:
            comando.append('--ytdl-format=bestvideo[height<=360]+bestaudio/best[height<=360]/best')
        elif "720p" in calidad:
            comando.append('--ytdl-format=bestvideo[height<=720]+bestaudio/best[height<=720]/best')
        elif "1080p" in calidad:
            comando.append('--ytdl-format=bestvideo[height<=1080]+bestaudio/best[height<=1080]/best')
<<<<<<< HEAD
        elif "1440p" in calidad:
            comando.append('--ytdl-format=bestvideo[height<=1440]+bestaudio/best[height<=1440]/best')
        elif "4K" in calidad:
            comando.append('--ytdl-format=bestvideo[height<=2160]+bestaudio/best[height<=2160]/best')
        # hwdec: usa la GPU si puede; slang+fallback: autoselecciona
        # subtítulos en español (luego inglés) cuando el video los trae.
        # Interfaz: controles OSD del propio mpv, título del video al
        # empezar (4 s), se queda abierto al terminar para ver el último
        # frame, retoma donde se dejó y limita la ventana al 90 % de la
        # pantalla para que un 4K no se salga de ella.
        comando += [
            f'--user-agent={self.USER_AGENT}',
            '--hwdec=auto-safe',
            '--slang=es,es-ES,es-419,en,en-orig',
            '--subs-fallback=yes',
            '--osd-duration=4000',
            '--keep-open=yes',
            '--save-position-on-quit=yes',
            '--cursor-autohide=3000',
            '--autofit-larger=90%x90%',
        ]
        comando += self._opciones_interfaz()
        if not subtitulos:
            comando.append('--sid=no')
=======
        comando.append(f'--user-agent={self.USER_AGENT}')
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
        ruta_ytdl = _ytdl_ejecutable()
        if ruta_ytdl:
            comando.append(f'--script-opts=ytdl_hook-ytdl_path={ruta_ytdl}')
        # Cada opción va con su propio -append: el valor de sub-langs lleva
        # comas y rompería un --ytdl-raw-options único, que separa por comas.
        if usar_cookies:
            comando.append(
                f"--ytdl-raw-options-append=cookies-from-browser={navegador.lower()}")
        if _impersonate_disponible():
<<<<<<< HEAD
            comando.append("--ytdl-raw-options-append=impersonate=chrome")
        runtime = _runtime_js()
        if runtime:
            comando.append(f"--ytdl-raw-options-append=js-runtimes={runtime}")
        if subtitulos and archivos_subtitulos:
            # Subtítulos ya descargados: se añaden como pistas externas para
            # que mpv no tenga que pedirlos (YouTube corta con 429 algunas).
            for ruta in archivos_subtitulos:
                comando.append(f"--sub-file={ruta}")
        elif subtitulos:
            # Sin descarga previa (otros sitios o si falló la de arriba), se
            # deja que ytdl_hook los pida. ignore-errors evita que un 429 en
            # los auto-traducidos tumbe todas las pistas.
            comando += [
                "--ytdl-raw-options-append=write-subs=",
                "--ytdl-raw-options-append=write-auto-subs=",
                "--ytdl-raw-options-append=sub-langs=es-419,es-ES,es,en,en-orig",
                "--ytdl-raw-options-append=ignore-errors=",
            ]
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
        if self.obtener_comando_base() is None:
=======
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
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
            return False, "No se encontró Flatpak ni MPV nativo en tu sistema."
        threading.Thread(
            target=self._lanzar_reproductor,
            args=(url, calidad, usar_cookies, navegador, on_error_temprano,
                  subtitulos),
            daemon=True,
        ).start()
        return True, None

    def _lanzar_reproductor(self, url, calidad, usar_cookies, navegador,
                            on_error_temprano, subtitulos):
        archivos_subs = []
        if subtitulos and _es_youtube(url):
            archivos_subs = self._descargar_subtitulos(url, usar_cookies, navegador)
        comando = self.construir_comando(
            url, calidad, usar_cookies, navegador, subtitulos, archivos_subs)
        if comando is None:
            on_error_temprano("No se encontró Flatpak ni MPV nativo en tu sistema.")
            return
        try:
            proceso = subprocess.Popen(
                comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except Exception as e:
            on_error_temprano(f"No se pudo iniciar el reproductor:\n{e}")
            return
        self._monitorear_proceso(proceso, on_error_temprano)

    def _descargar_subtitulos(self, url, usar_cookies, navegador):
        """Baja los subtítulos a disco con yt-dlp y devuelve las rutas .srt.

        No se dejan como streams para ytdl_hook porque YouTube responde 429
        a los subtítulos auto-traducidos (el "Spanish" de un video en inglés)
        y mpv los elegía primero por --slang: la pista quedaba vacía y no se
        veía ningún subtítulo. Las pistas originales sí se descargan y se
        pasan al reproductor con --sub-file.
        """
        ejecutable = _ytdl_ejecutable()
        carpeta = _carpeta_subtitulos()
        if ejecutable is None or carpeta is None:
            return []
        opciones = []
        runtime = _runtime_js()
        if runtime:
            opciones += ["--js-runtimes", runtime]
        if usar_cookies and navegador:
            opciones += ["--cookies-from-browser", navegador.lower()]
        if _impersonate_disponible():
            opciones += ["--impersonate", "chrome"]
        comando = [
            ejecutable,
            "--no-warnings",
            "--skip-download",
            "--no-playlist",
            "--ignore-errors",
            "--write-subs",
            "--write-auto-subs",
            "--sub-langs", "es,es-ES,es-419,en,en-orig",
            "--sub-format", "srt/best",
            "--paths", carpeta,
            "-o", "%(id)s.%(ext)s",
            *opciones,
            url,
        ]
        try:
            subprocess.run(
                comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=60, creationflags=_SIN_CONSOLA,
            )
        except Exception:
            return []
        try:
            nombres = os.listdir(carpeta)
        except OSError:
            return []
        return sorted(
            (os.path.join(carpeta, nombre)
             for nombre in nombres
             if nombre.lower().endswith(".srt")),
            key=_orden_subtitulos,
        )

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
    def abrir_enlace(url):
        try:
            webbrowser.open(url)
        except Exception:
            pass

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
<<<<<<< HEAD
            # Verificación: gyan.dev publica el SHA-256; si no coincide, no
            # se instala nada.
            esperado = _sha256_publicado(FFMPEG_WIN_SHA_URL)
            obtenido = _descargar_a_archivo(FFMPEG_WIN_URL, zip_tmp)
            registrar_log(f"ffmpeg: SHA-256 descargado={obtenido} esperado={esperado}")
            if esperado and obtenido != esperado:
                raise IOError("El SHA-256 de ffmpeg no coincide con el publicado.")
=======
            print("[DEBUG] Descargando ffmpeg portátil (solo la primera vez)...")
            urllib.request.urlretrieve(FFMPEG_WIN_URL, zip_tmp)
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
            with zipfile.ZipFile(zip_tmp) as z:
                for nombre in z.namelist():
                    base = os.path.basename(nombre)
                    if base.lower() in ("ffmpeg.exe", "ffprobe.exe"):
                        with z.open(nombre) as origen, open(os.path.join(destino, base), "wb") as salida:
                            shutil.copyfileobj(origen, salida)
            os.remove(zip_tmp)
            if os.path.isfile(os.path.join(destino, "ffmpeg.exe")):
                registrar_log("ffmpeg: instalado junto a la app.")
                return destino
        except Exception as e:
            registrar_log(f"ERROR ffmpeg: {e}")
            print(f"[ERROR] No se pudo descargar ffmpeg automáticamente: {e}")
        return None

    # ----------------------------------------------------------------------
    # DESCARGA CON API NATIVA (compatible con PyInstaller)
    # ----------------------------------------------------------------------
<<<<<<< HEAD
    @staticmethod
    def _ruta_archivo_descargas(carpeta_destino):
        return os.path.join(carpeta_destino, ".mpv_launcher_archive.txt")

    @staticmethod
    def _comando_descarga(exe, url, formato, carpeta_destino, usar_cookies,
                          navegador, carpeta_ffmpeg=None,
                          subtitulos_descarga=False, usar_archivo=False):
        comando = [
            exe, "--newline", "--no-colors", "--progress",
            "--progress-template",
            # Formato estable que leemos línea a línea más abajo.
            "download:PROGRESO %(progress.downloaded_bytes)s "
            "%(progress.total_bytes)s %(progress._percent_str)s "
            "%(progress.speed)s %(progress.eta)s",
            "-f", formato,
            "--merge-output-format", "mp4",
            "-o", os.path.join(carpeta_destino, "%(title)s.%(ext)s"),
        ]
        if usar_archivo:
            comando += ["--download-archive",
                        MPVModel._ruta_archivo_descargas(carpeta_destino)]
        if subtitulos_descarga:
            comando += [
                "--write-subs", "--write-auto-subs",
                "--sub-langs", "es,es-ES,es-419,en,en-orig",
                "--embed-subs",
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

    def _leer_lista_json(self, ejecutable, url, usar_cookies, navegador, timeout):
        """Pide a yt-dlp la lista de una URL sin extraer cada vídeo (rápido)."""
        comando = [ejecutable, "--no-warnings", "--skip-download",
                   "--flat-playlist", "-J"]
        if usar_cookies and navegador:
            comando += ["--cookies-from-browser", navegador.lower()]
        if _impersonate_disponible():
            comando += ["--impersonate", "chrome"]
        runtime = _runtime_js()
        if runtime:
            comando += ["--js-runtimes", runtime]
        comando.append(url)
        try:
            resultado = subprocess.run(
                comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=timeout, creationflags=_SIN_CONSOLA)
        except Exception:
            return None
        if resultado.returncode != 0:
            return None
        try:
            return json.loads((resultado.stdout or b"").decode("utf-8", "replace"))
        except ValueError:
            return None

    def _leer_canal(self, ejecutable, pestanas, usar_cookies, navegador, timeout):
        """Vídeos de cada pestaña del canal y las URLs con las que bajarlos.

        yt-dlp no descarga las pestañas de un canal juntas: una URL de canal
        acaba en su pestaña «Vídeos», así que se piden las tres (Vídeos, En
        vivo, Shorts) por separado, en el mismo orden en que se listan aquí.
        """
        entradas, urls = [], []
        for pestana in pestanas:
            destino = pestana.get("webpage_url") or pestana.get("url")
            if not destino:
                continue
            datos = self._leer_lista_json(
                ejecutable, destino, usar_cookies, navegador, timeout)
            if not datos:
                continue
            nuevas = [e for e in (datos.get("entries") or []) if e]
            if nuevas:
                entradas.extend(nuevas)
                urls.append(destino)
        return entradas, urls

    def obtener_lista(self, url, usar_cookies, navegador, timeout=300):
        """Lee las canciones de un álbum, una lista o un canal sin descargar.

        Devuelve {'titulo', 'pistas', 'total'} o None cuando la URL es un
        solo vídeo, falta yt-dlp o la lectura falla (en ese caso la descarga
        sigue funcionando como antes, sin carpeta de colección).

        En el canal de un artista (music.youtube.com/@Artista, /channel/…)
        yt-dlp no devuelve las canciones sino las pestañas del canal, así que
        se leen una a una y se unen: es el catálogo completo del artista.
        """
        ejecutable = _ytdl_ejecutable()
        if ejecutable is None:
            return None
        datos = self._leer_lista_json(
            ejecutable, url, usar_cookies, navegador, timeout)
        if not datos:
            return None
        entradas = [entrada for entrada in (datos.get("entries") or []) if entrada]
        pestanas = []
        if entradas and all(e.get("_type") == "playlist" for e in entradas):
            entradas, pestanas = self._leer_canal(
                ejecutable, entradas, usar_cookies, navegador, timeout)
        if len(entradas) < 2:  # un vídeo suelto no es una colección
            return None
        pistas = []
        total_segundos = 0
        for posicion, entrada in enumerate(entradas, 1):
            segundos = entrada.get("duration")
            pistas.append({
                "indice": posicion,
                "titulo": entrada.get("title") or f"Pista {posicion}",
                "duracion": _duracion_texto(segundos),
            })
            if isinstance(segundos, (int, float)):
                total_segundos += int(segundos)
        return {
            "titulo": _sin_topic(datos.get("title") or datos.get("id") or "Álbum"),
            "pistas": pistas,
            "total": _duracion_texto(total_segundos),
            # URLs de las pestañas del canal (vacío en un álbum o lista).
            "pestanas": pestanas,
        }

    @staticmethod
    def _comando_descarga_audio(exe, url, formato_audio, carpeta_destino,
                                usar_cookies, navegador, carpeta_ffmpeg=None,
                                album=None, pestanas=None, usar_archivo=False):
        """Comando de yt-dlp para bajar solo el audio, sin perder calidad.

        Hay dos destinos: «Opus» (lo que sirve YouTube tal cual, ~160 kbps,
        el que mejor suena) y «MP4/M4A» (AAC, el más compatible). En ambos se
        pide primero la pista que ya viene en ese códec, así ffmpeg solo la
        remuxea y no hay recompresión ni pérdida extra. También se incrusta la
        carátula (la miniatura del vídeo, que en un álbum es su portada) si el
        sitio la ofrece; yt-dlp la convierte a png/jpg y usa mutagen.
        """
        formato = (formato_audio or "").lower()
        comando = [
            exe, "--newline", "--no-colors", "--progress",
            "--progress-template",
            "download:PROGRESO %(progress.downloaded_bytes)s "
            "%(progress.total_bytes)s %(progress._percent_str)s "
            "%(progress.speed)s %(progress.eta)s",
            "--embed-metadata", "--embed-thumbnail", "--embed-chapters",
            "--no-embed-info-json",
            # Metadatos de música: artista, álbum (lista), número de pista y
            # año, para que el reproductor del móvil los reconozca.
            "--parse-metadata", "uploader:artist",
            "--parse-metadata", "playlist_title:album",
            "--parse-metadata", "playlist_index:track",
            "--parse-metadata", "release_date:release_year",
            # Los canales automáticos de música se llaman «Artista - Topic»:
            # se quita el sufijo para que el móvil filtre por el artista real.
            "--replace-in-metadata", "uploader,channel", r"\s*-\s*Topic$", "",
        ]
        if usar_archivo:
            comando += ["--download-archive",
                        MPVModel._ruta_archivo_descargas(
                            os.path.join(carpeta_destino,
                                         _nombre_seguro(album)) if album
                            else carpeta_destino)]
        if album and pestanas:
            # Canal completo: cada pestaña reinicia %(playlist_index), así que
            # se numera con %(autonumber), que sigue de corrido entre ellas.
            comando += [
                "--yes-playlist",
                "-o", os.path.join(carpeta_destino, _nombre_seguro(album),
                                   "%(autonumber)03d - %(title)s.%(ext)s"),
            ]
        elif album:
            # Una carpeta por álbum, con las pistas numeradas en orden.
            comando += [
                "--yes-playlist",
                "-o", os.path.join(carpeta_destino, _nombre_seguro(album),
                                   "%(playlist_index)02d - %(title)s.%(ext)s"),
            ]
        else:
            comando += ["-o", os.path.join(carpeta_destino, "%(title)s.%(ext)s")]
        if "mp3" in formato:
            comando += [
                "-f", "bestaudio/best",
                "-x", "--audio-format", "mp3", "--audio-quality", "0",
            ]
        elif "mp4" in formato or "m4a" in formato or "aac" in formato:
            comando += [
                "-f", "bestaudio[ext=m4a]/bestaudio/best",
                "-x", "--audio-format", "m4a",
            ]
        else:
            # Opus: se prefiere la pista que ya viene en Opus (webm de
            # YouTube), que se remuxea sin recomprimir.
            comando += [
                "-f", "bestaudio[acodec*=opus]/bestaudio/best",
                "-x", "--audio-format", "opus", "--audio-quality", "0",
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
        if pestanas:
            # El canal entero, pestaña a pestaña, en un solo proceso.
            comando.extend(pestanas)
        else:
            comando.append(url)
        return comando

    def _lanzar_descarga(self, url, carpeta_destino, construir_comando,
                         on_iniciado, on_progreso, on_finalizado, on_cancelada):
        """Arranca yt-dlp en segundo plano. Devuelve (True, Descarga) o error.

        Los fallos previos se devuelven como mensaje (el controlador los
        muestra una sola vez); on_finalizado se reserva al resultado real.
        """
        exe = _ytdl_ejecutable()
        if exe is None:
            return False, (
                "No se encontró el ejecutable de yt-dlp.\n\n"
                "Coloca yt-dlp.exe junto a la aplicación o pulsa «↻ yt-dlp»."
            )
=======
    def descargar_video(self, url, calidad, usar_cookies, navegador,
                         carpeta_destino, on_iniciado, on_progreso, on_finalizado):
        if not YTDLP_DISPONIBLE:
            on_finalizado(False, "yt-dlp o curl_cffi no están disponibles en este empaquetado.")
            return False, None

>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
        if not os.path.isdir(carpeta_destino):
            on_finalizado(False, f"La carpeta de destino no existe:\n{carpeta_destino}")
            return False, None

<<<<<<< HEAD
        registrar_log(f"DESCARGA url={url} carpeta={carpeta_destino}")
        descarga = Descarga()

        def avisar_cancelada():
            if on_cancelada is not None:
                on_cancelada()

        def trabajo():
            carpeta_ffmpeg = self.asegurar_ffmpeg()
            if descarga.cancelada.is_set():
                avisar_cancelada()
                return
            comando = construir_comando(exe, carpeta_ffmpeg)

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

    def descargar_video(self, url, calidad, usar_cookies, navegador,
                        carpeta_destino, on_iniciado, on_progreso, on_finalizado,
                        on_cancelada=None, subtitulos_descarga=False,
                        usar_archivo=False):
        """Descarga el vídeo completo (con audio) en segundo plano."""
        if "360p" in calidad:
            formato = "bestvideo[height<=360]+bestaudio/best[height<=360]/best"
        elif "720p" in calidad:
            formato = "bestvideo[height<=720]+bestaudio/best[height<=720]/best"
        elif "1080p" in calidad:
            formato = "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best"
        elif "1440p" in calidad:
            formato = "bestvideo[height<=1440]+bestaudio/best[height<=1440]/best"
        elif "4K" in calidad:
            formato = "bestvideo[height<=2160]+bestaudio/best[height<=2160]/best"
        else:
            formato = "bestvideo+bestaudio/best"
        return self._lanzar_descarga(
            url, carpeta_destino,
            lambda exe, ffmpeg: self._comando_descarga(
                exe, url, formato, carpeta_destino, usar_cookies, navegador,
                ffmpeg, subtitulos_descarga, usar_archivo),
            on_iniciado, on_progreso, on_finalizado, on_cancelada)

    def descargar_audio(self, url, formato_audio, usar_cookies, navegador,
                        carpeta_destino, on_iniciado, on_progreso, on_finalizado,
                        on_cancelada=None, album=None, pestanas=None,
                        usar_archivo=False):
        """Descarga solo la música (audio) en segundo plano.

        Con `album` (el título de la lista) cada pista va numerada dentro de
        una carpeta con ese nombre, en vez de sueltas en la carpeta elegida.
        Con `pestanas` (canal de artista) se baja el canal entero, uniendo sus
        pestañas en la misma carpeta y con una sola numeración.
        """
        return self._lanzar_descarga(
            url, carpeta_destino,
            lambda exe, ffmpeg: self._comando_descarga_audio(
                exe, url, formato_audio, carpeta_destino, usar_cookies,
                navegador, ffmpeg, album, pestanas, usar_archivo),
            on_iniciado, on_progreso, on_finalizado, on_cancelada)

    @staticmethod
    def _porcentaje_de_progreso(linea):
        """Saca el porcentaje de 'PROGRESO <bytes> <total> <pct> <vel> <eta>'."""
        partes = linea.split()
        if len(partes) >= 4:
            descargado, total = partes[1], partes[2]
            if descargado.isdigit() and total.isdigit() and int(total) > 0:
                return int(descargado) * 100 / int(total)
        try:
            return float(partes[3].rstrip("%")) if len(partes) >= 4 else None
        except (ValueError, IndexError):
            return None

    @staticmethod
    def _detalle_de_progreso(linea):
        """'12,4 MB/s · faltan 02:31' a partir de la línea de progreso."""
        partes = linea.split()
        if len(partes) < 6:
            return ""
        try:
            velocidad = float(partes[4])
        except ValueError:
            velocidad = 0
        try:
            eta = int(float(partes[5]))
        except ValueError:
            eta = 0
        trozos = []
        if velocidad > 0:
            trozos.append(f"{velocidad / (1024 * 1024):.1f} MB/s")
        if eta > 0:
            trozos.append(f"faltan {_duracion_texto(eta)}")
        return " · ".join(trozos)

    @staticmethod
    def _seguir_descarga(descarga, on_iniciado, on_progreso, on_finalizado,
                         avisar_cancelada):
        proceso = descarga.proceso
        iniciado = False
        detalles = []          # últimas líneas, como contexto
        errores = []           # líneas ERROR: (lo que realmente falló)
        num_errores = 0
        algo_descargado = False
        for cruda in proceso.stdout:
            linea = cruda.decode("utf-8", "replace").rstrip()
            if linea.startswith("PROGRESO "):
                if not iniciado:
                    iniciado = True
                    on_iniciado()
                porcentaje = MPVModel._porcentaje_de_progreso(linea)
                if porcentaje is not None:
                    on_progreso(porcentaje,
                                MPVModel._detalle_de_progreso(linea))
            elif linea:
                detalles.append(linea)
                del detalles[:-8]
                if "ERROR:" in linea:
                    num_errores += 1
                    if len(errores) < _MAX_ERRORES:
                        errores.append(linea)
                elif any(marca in linea for marca in _MARCAS_DESCARGA_OK):
                    algo_descargado = True
        codigo = proceso.wait()
        if errores:
            registrar_log("DESCARGA errores: " + " | ".join(errores))
        registrar_log(f"DESCARGA fin codigo={codigo} errores={num_errores} "
                      f"descargado={algo_descargado}")

        if descarga.cancelada.is_set():
            avisar_cancelada()
        elif codigo == 0:
            on_finalizado(True, "Descarga completada.")
        elif errores and algo_descargado:
            # Lista con alguna pista retirada, privada o no disponible: el
            # resto sí se bajó, así que no es un fallo de la descarga entera.
            on_finalizado(
                True,
                f"Descarga completada, pero falló {num_errores} pista(s).\n\n"
                + _resumen_errores(errores))
        else:
            detalle = "\n".join(errores or detalles) or "(sin detalles)"
            if "403" in detalle or "Forbidden" in detalle:
                detalle += "\n\n⚠️ Bloqueo de Cloudflare (403)."
            on_finalizado(False, f"La descarga falló.\n\nDetalle:\n{detalle}")
=======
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
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)

        if usar_cookies:
            ydl_opts['cookiesfrombrowser'] = (navegador.lower(),)

<<<<<<< HEAD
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
        """Descarga el yt-dlp oficial junto a la app. Devuelve (ok, mensaje).

        Verifica el SHA-256 contra el SHA2-256SUMS publicado por el
        proyecto; si no coincide, no se instala."""
        nombre_local = "yt-dlp.exe" if _es_windows() else "yt-dlp"
        destino = os.path.join(_directorio_base(), nombre_local)
        temporal = destino + ".nuevo"
        nombre_asset = self._asset_ytdlp()
        url = self.YTDLP_RELEASES + nombre_asset
        try:
            esperado = _sha256_publicado(
                self.YTDLP_RELEASES + "SHA2-256SUMS", nombre_asset)
            obtenido = _descargar_a_archivo(
                url, temporal, on_progreso=on_progreso,
                user_agent=self.USER_AGENT)
            registrar_log(f"yt-dlp: SHA-256 descargado={obtenido} esperado={esperado}")
            if esperado and obtenido != esperado:
                raise IOError("El SHA-256 de yt-dlp no coincide con el publicado.")
            if os.path.getsize(temporal) < 1024 * 1024:
                raise IOError("El archivo descargado es demasiado pequeño; "
                              "no parece el ejecutable de yt-dlp.")
        except Exception as e:
            registrar_log(f"ERROR yt-dlp: {e}")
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
=======
        def run_download():
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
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

<<<<<<< HEAD
        version = ""
        try:
            salida = subprocess.run(
                [destino, "--version"], capture_output=True, text=True, timeout=30)
            if salida.returncode == 0 and salida.stdout.strip():
                version = salida.stdout.strip().splitlines()[0]
        except Exception:
            pass
        detalle = f" (versión {version})" if version else ""
        # El binario oficial no trae curl_cffi: si se pierde, los sitios
        # protegidos por Cloudflare dejan de funcionar sin avisar.
        _impersonate_disponible.cache_clear()
        aviso = ""
        if not _impersonate_disponible():
            aviso = ("\n\nAviso: este binario oficial no incluye curl_cffi, así que "
                     "los sitios protegidos por Cloudflare (Pornhub y similares) "
                     "pueden fallar. Recompila 'yt-dlp.spec' para recuperarlos.")
        return True, (
            f"yt-dlp actualizado{detalle}. Se usa al reproducir y al descargar.{aviso}")
=======
        threading.Thread(target=run_download, daemon=True).start()
        return True, None
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)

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