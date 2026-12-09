"""
Vista: construye la interfaz gráfica (Tkinter/ttk).
"""
import os
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, messagebox, filedialog

BG = "#12131a"
BG_CARD = "#1b1d27"
FG = "#f2f4f8"
FG_MUTED = "#8b90a8"
ACCENT = "#8b5cf6"
ACCENT_HOVER = "#7c4df0"
ENTRY_BG = "#242734"
BORDER = "#31354a"
OK = "#3fb950"
ERROR = "#ef5f6b"
BREAKPOINT_ANCHO = 560
PLACEHOLDER = "Pega aquí el enlace del video…"
# Formatos de audio: Opus es lo que mejor suena (y lo que sirve YouTube tal
# cual, sin recomprimir); MP4/M4A es AAC, el más compatible.
_AUDIO_OPUS = "Opus"
_AUDIO_MP4 = "MP4 / M4A"
_AUDIO_MP3 = "MP3"

FUENTE = "TkDefaultFont"


def _habilitar_alta_dpi():
    """Evita que la ventana se vea borrosa en pantallas con escalado (Windows)."""
    if os.name != "nt":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _titulo_oscuro(ventana):
    """Pinta la barra de título en modo oscuro (Windows 10/11)."""
    if os.name != "nt":
        return
    try:
        import ctypes

        hwnd = ctypes.windll.user32.GetParent(ventana.winfo_id())
        valor = ctypes.c_int(1)
        for atributo in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE / variante antigua
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, atributo, ctypes.byref(valor), ctypes.sizeof(valor)
            ) == 0:
                break
    except Exception:
        pass


class MPVView(tk.Tk):
    def __init__(self):
        _habilitar_alta_dpi()
        super().__init__()
        global FUENTE
        familias = set(tkfont.families(self))
        for candidata in ("Segoe UI", "Inter", "Helvetica Neue", "DejaVu Sans", "Helvetica"):
            if candidata in familias:
                FUENTE = candidata
                break

        self.title("MPV Launcher")
        self._escala = max(1.0, self.winfo_fpixels("1i") / 96.0)
        self._modo_compacto = None
        self._placeholder_activo = False
        self._cb_reproducir = None
        self._cb_pegar = None
        self._cb_estado = None
        self._cb_historial = None
        self._cb_diagnostico = None

        ancho, alto = int(640 * self._escala), int(700 * self._escala)
        x = max(0, (self.winfo_screenwidth() - ancho) // 2)
        y = max(0, (self.winfo_screenheight() - alto) // 3)
        self.geometry(f"{ancho}x{alto}+{x}+{y}")
<<<<<<< HEAD
        self.minsize(int(490 * self._escala), int(700 * self._escala))
=======
        self.minsize(int(380 * self._escala), int(560 * self._escala))
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
        self.resizable(True, True)
        self.configure(bg=BG)

        self._configurar_estilos()
        self._construir_widgets()
        self.bind("<Configure>", self._on_resize)
        self.bind("<Return>", self._on_enter)
        self._aplicar_modo(compacto=False)
        self._mostrar_placeholder()
        _titulo_oscuro(self)

    # ------------------------------------------------------------------
    # Estilos
    # ------------------------------------------------------------------
    def _configurar_estilos(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=BG_CARD)
        style.configure("TLabel", background=BG, foreground=FG, font=(FUENTE, 10))
        style.configure("Card.TLabel", background=BG_CARD, foreground=FG, font=(FUENTE, 10))
        style.configure("Title.TLabel", background=BG, foreground=FG, font=(FUENTE, 20, "bold"))
        style.configure("Subtitle.TLabel", background=BG, foreground=FG_MUTED, font=(FUENTE, 10))
        style.configure("Section.TLabel", background=BG_CARD, foreground=ACCENT, font=(FUENTE, 9, "bold"))
        style.configure("Field.TLabel", background=BG_CARD, foreground=FG_MUTED, font=(FUENTE, 9, "bold"))
        style.configure("Status.TLabel", background=BG, foreground=FG_MUTED, font=(FUENTE, 9))
        style.configure("Hint.TLabel", background=BG, foreground=BORDER, font=(FUENTE, 9))
        style.configure("Pct.TLabel", background=BG_CARD, foreground=ACCENT, font=(FUENTE, 22, "bold"))

        style.configure("TEntry",
                        fieldbackground=ENTRY_BG, foreground=FG, insertcolor=FG,
                        bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                        borderwidth=1, padding=10)
        style.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])
        style.configure("Placeholder.TEntry",
                        fieldbackground=ENTRY_BG, foreground=FG_MUTED, insertcolor=FG_MUTED,
                        bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                        borderwidth=1, padding=10)

        style.configure("TCheckbutton", background=BG_CARD, foreground=FG, font=(FUENTE, 9))
        style.map("TCheckbutton",
                  background=[("active", BG_CARD)],
                  indicatorcolor=[("selected", ACCENT), ("!selected", ENTRY_BG)])
        style.configure("Card.TRadiobutton", background=BG_CARD, foreground=FG,
                        font=(FUENTE, 9))
        style.map("Card.TRadiobutton",
                  background=[("active", BG_CARD)],
                  foreground=[("active", FG)],
                  indicatorcolor=[("selected", ACCENT), ("!selected", ENTRY_BG)])

        style.configure("TCombobox",
                        fieldbackground=ENTRY_BG, background=ENTRY_BG, foreground=FG,
                        arrowcolor=FG_MUTED, bordercolor=BORDER, lightcolor=BORDER,
                        darkcolor=BORDER, padding=6)
        style.map("TCombobox",
                  fieldbackground=[("readonly", ENTRY_BG)],
                  foreground=[("readonly", FG)],
                  bordercolor=[("focus", ACCENT), ("!focus", BORDER)])
        # La lista desplegable del combobox no hereda el tema: se pinta aparte.
        self.option_add("*TCombobox*Listbox.background", ENTRY_BG)
        self.option_add("*TCombobox*Listbox.foreground", FG)
        self.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        self.option_add("*TCombobox*Listbox.selectForeground", "white")
        self.option_add("*TCombobox*Listbox.font", (FUENTE, 10))
        self.option_add("*TCombobox*Listbox.borderWidth", 0)

        style.configure("Secondary.TButton",
                        background=ENTRY_BG, foreground=FG, borderwidth=0,
                        font=(FUENTE, 9, "bold"), padding=(14, 8))
        style.map("Secondary.TButton",
                  background=[("active", BORDER), ("disabled", BG_CARD)],
                  foreground=[("disabled", FG_MUTED)])

        style.configure("Play.TButton",
                        background=ACCENT, foreground="white", borderwidth=0,
                        font=(FUENTE, 12, "bold"), padding=(12, 14))
        style.map("Play.TButton",
                  background=[("active", ACCENT_HOVER), ("disabled", ENTRY_BG)],
                  foreground=[("disabled", FG_MUTED)])

        style.configure("Download.TButton",
                        background=BG_CARD, foreground=FG, borderwidth=1,
                        bordercolor=BORDER, font=(FUENTE, 10, "bold"), padding=(12, 12))
        style.map("Download.TButton",
                  background=[("active", ENTRY_BG), ("disabled", BG)],
                  foreground=[("disabled", FG_MUTED)],
                  bordercolor=[("active", ACCENT), ("disabled", BORDER)])

        style.configure("TProgressbar",
                        troughcolor=ENTRY_BG, background=ACCENT, bordercolor=ENTRY_BG,
                        lightcolor=ACCENT, darkcolor=ACCENT, thickness=8)

    # ------------------------------------------------------------------
    # Construcción de widgets
    # ------------------------------------------------------------------
    def _construir_widgets(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.main_frame = ttk.Frame(self, padding=(26, 24))
        self.main_frame.grid(row=0, column=0, sticky="nsew")
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.rowconfigure(6, weight=1)

        # --- Cabecera -------------------------------------------------
        header = ttk.Frame(self.main_frame)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        self.titulo_label = ttk.Label(header, text="▶  MPV Launcher", style="Title.TLabel")
        self.titulo_label.grid(row=0, column=0, sticky="w")
        self.subtitulo_label = ttk.Label(
            header, text="Pega un enlace de video o playlist y dale play.",
            style="Subtitle.TLabel")
        self.subtitulo_label.grid(row=1, column=0, sticky="w", pady=(4, 0))

<<<<<<< HEAD
        self._texto_actualizar_original = "↻  yt-dlp"
        self.btn_actualizar = ttk.Button(
            header, text=self._texto_actualizar_original,
            style="Secondary.TButton", cursor="hand2")
        self.btn_actualizar.grid(row=0, column=1, rowspan=2, sticky="e", padx=(12, 0))
        self.btn_estado = ttk.Button(
            header, text="Estado", style="Secondary.TButton", cursor="hand2")
        self.btn_estado.grid(row=0, column=2, rowspan=2, sticky="e", padx=(8, 0))
        self.btn_historial = ttk.Button(
            header, text="Historial", style="Secondary.TButton", cursor="hand2")
        self.btn_historial.grid(row=0, column=3, rowspan=2, sticky="e", padx=(8, 0))

=======
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
        separator = tk.Frame(self.main_frame, height=1, bg=BORDER)
        separator.grid(row=1, column=0, sticky="ew", pady=(16, 18))

        # --- URL ------------------------------------------------------
        self.frame_url = ttk.Frame(self.main_frame)
        self.frame_url.grid(row=2, column=0, sticky="ew", pady=(0, 18))
        self.frame_url.columnconfigure(0, weight=1)
        self.url_entry = ttk.Entry(self.frame_url, font=(FUENTE, 11))
        self.url_entry.bind("<FocusIn>", self._on_entry_focus_in)
        self.url_entry.bind("<FocusOut>", self._on_entry_focus_out)
        self.btn_pegar = ttk.Button(self.frame_url, text="PEGAR", style="Secondary.TButton",
                                    cursor="hand2")

        # --- Parámetros -----------------------------------------------
        self.frame_config = ttk.Frame(self.main_frame, style="Card.TFrame", padding=(18, 16))
        self.frame_config.grid(row=3, column=0, sticky="ew", pady=(0, 18))
        self.frame_config.columnconfigure(0, weight=1)
        self.frame_config.columnconfigure(1, weight=1)
        ttk.Label(self.frame_config, text="PARÁMETROS", style="Section.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))

        self.calidad_var = tk.StringVar(value="720p (Recomendado para Audios)")
        self.usar_cookies_var = tk.BooleanVar(value=False)
<<<<<<< HEAD
        self.subtitulos_var = tk.BooleanVar(value=True)
        self.subtitulos_descarga_var = tk.BooleanVar(value=False)
        self.usar_archivo_var = tk.BooleanVar(value=False)
=======
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
        self.navegador_var = tk.StringVar(value="Brave")
        self.formato_audio_var = tk.StringVar(value=_AUDIO_OPUS)

        self.label_calidad = ttk.Label(self.frame_config, text="CALIDAD", style="Field.TLabel")
        self.combo_calidad = ttk.Combobox(self.frame_config, textvariable=self.calidad_var,
                                          state="readonly", cursor="hand2")
        self.combo_calidad['values'] = (
            "360p (Ligero)", "720p (Recomendado para Audios)",
            "1080p (FHD)", "1440p (QHD)", "4K (UHD)", "Máxima Calidad")

        self.label_audio = ttk.Label(self.frame_config, text="FORMATO DE AUDIO",
                                     style="Field.TLabel")
        self.frame_audio = ttk.Frame(self.frame_config, style="Card.TFrame")
        self.radio_opus = ttk.Radiobutton(
            self.frame_audio, text=f"{_AUDIO_OPUS}  ·  mejor calidad (móvil)",
            variable=self.formato_audio_var, value=_AUDIO_OPUS,
            style="Card.TRadiobutton", cursor="hand2")
        self.radio_mp4 = ttk.Radiobutton(
            self.frame_audio, text=f"{_AUDIO_MP4}  ·  compatible con todo",
            variable=self.formato_audio_var, value=_AUDIO_MP4,
            style="Card.TRadiobutton", cursor="hand2")
        self.radio_mp3 = ttk.Radiobutton(
            self.frame_audio, text=f"{_AUDIO_MP3}  ·  universal",
            variable=self.formato_audio_var, value=_AUDIO_MP3,
            style="Card.TRadiobutton", cursor="hand2")
        self.radio_opus.grid(row=0, column=0, sticky="w")
        self.radio_mp4.grid(row=0, column=1, sticky="w", padx=(18, 0))
        self.radio_mp3.grid(row=0, column=2, sticky="w", padx=(18, 0))

        self.label_nav = ttk.Label(self.frame_config, text="NAVEGADOR (COOKIES)", style="Field.TLabel")
        self.combo_nav = ttk.Combobox(self.frame_config, textvariable=self.navegador_var,
                                      state="readonly", cursor="hand2")
        self.combo_nav['values'] = ("Brave", "Chrome", "Firefox", "Edge")

        self.chk_cookies = ttk.Checkbutton(
            self.frame_config,
            text="Usar cookies del navegador (solo si el video pide verificación)",
            variable=self.usar_cookies_var, cursor="hand2")

<<<<<<< HEAD
        self.chk_subs = ttk.Checkbutton(
            self.frame_config,
            text="Mostrar subtítulos si el video los tiene (español, luego inglés)",
            variable=self.subtitulos_var, cursor="hand2")

        self.chk_subs_descarga = ttk.Checkbutton(
            self.frame_config,
            text="Incrustar subtítulos también en el video descargado",
            variable=self.subtitulos_descarga_var, cursor="hand2")

        self.chk_archivo = ttk.Checkbutton(
            self.frame_config,
            text="Saltar lo ya descargado (archivo de descargas)",
            variable=self.usar_archivo_var, cursor="hand2")

=======
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
        # --- Acciones -------------------------------------------------
        self.btn_play = ttk.Button(self.main_frame, text="▶   REPRODUCIR VIDEO",
                                   style="Play.TButton", cursor="hand2")
        self.btn_play.grid(row=4, column=0, sticky="ew", pady=(0, 10))

        self._texto_descargar_original = "⬇  VIDEO"
        self._texto_descargar_audio_original = "♫  AUDIO"
        self.frame_descargas = ttk.Frame(self.main_frame)
        self.frame_descargas.grid(row=5, column=0, sticky="ew")
        self.frame_descargas.columnconfigure(0, weight=1, uniform="descargas")
        self.frame_descargas.columnconfigure(1, weight=1, uniform="descargas")
        self.btn_descargar = ttk.Button(self.frame_descargas, text=self._texto_descargar_original,
                                        style="Download.TButton", cursor="hand2")
        self.btn_descargar.grid(row=0, column=0, sticky="ew")
        self.btn_descargar_audio = ttk.Button(
            self.frame_descargas, text=self._texto_descargar_audio_original,
            style="Download.TButton", cursor="hand2")
        self.btn_descargar_audio.grid(row=0, column=1, sticky="ew", padx=(10, 0))

        # --- Barra de estado -----------------------------------------
        estado = ttk.Frame(self.main_frame)
        estado.grid(row=7, column=0, sticky="ew", pady=(14, 0))
        estado.columnconfigure(1, weight=1)
        self._lienzo_punto = tk.Canvas(estado, width=8, height=8, bg=BG, highlightthickness=0)
        self._lienzo_punto.grid(row=0, column=0, padx=(2, 8))
        self._punto = self._lienzo_punto.create_oval(1, 1, 7, 7, fill=FG_MUTED, outline="")
        self.label_estado = ttk.Label(estado, text="Listo", style="Status.TLabel")
        self.label_estado.grid(row=0, column=1, sticky="w")
        self.label_atajo = ttk.Label(estado, text="Enter = reproducir", style="Hint.TLabel")
        self.label_atajo.grid(row=0, column=2, sticky="e")

        self._ventana_descarga = None
        self._ventana_album = None
        self._toast_actual = None

    # ------------------------------------------------------------------
    # Placeholder del campo URL
    # ------------------------------------------------------------------
    def _mostrar_placeholder(self):
        self._placeholder_activo = True
        self.url_entry.configure(style="Placeholder.TEntry")
        self.url_entry.delete(0, tk.END)
        self.url_entry.insert(0, PLACEHOLDER)

    def _ocultar_placeholder(self):
        if self._placeholder_activo:
            self._placeholder_activo = False
            self.url_entry.delete(0, tk.END)
            self.url_entry.configure(style="TEntry")

    def _on_entry_focus_in(self, _evento):
        self._ocultar_placeholder()

    def _on_entry_focus_out(self, _evento):
        if not self.url_entry.get().strip():
            self._mostrar_placeholder()

    def _on_enter(self, _evento=None):
        if self._cb_reproducir is not None:
            self._cb_reproducir()
            return "break"

    # ------------------------------------------------------------------
    # Modo responsive
    # ------------------------------------------------------------------
    def _on_resize(self, event):
        if event.widget is not self:
            return
        compacto = self.winfo_width() < int(BREAKPOINT_ANCHO * self._escala)
        if compacto != self._modo_compacto:
            self._aplicar_modo(compacto)

    def _aplicar_modo(self, compacto):
        self._modo_compacto = compacto
        for w in (self.url_entry, self.btn_pegar):
            w.grid_forget()
        self.url_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.btn_pegar.grid(row=0, column=1, sticky="e")

        for w in (self.label_calidad, self.combo_calidad, self.label_nav,
<<<<<<< HEAD
                  self.combo_nav, self.label_audio, self.frame_audio,
                  self.chk_cookies, self.chk_subs, self.chk_subs_descarga,
                  self.chk_archivo):
=======
                  self.combo_nav, self.chk_cookies):
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
            w.grid_forget()
        if compacto:
            self.label_calidad.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 4))
            self.combo_calidad.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 12))
            self.label_nav.grid(row=3, column=0, columnspan=2, sticky="w", pady=(0, 4))
            self.combo_nav.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0, 12))
<<<<<<< HEAD
            self.label_audio.grid(row=5, column=0, columnspan=2, sticky="w", pady=(0, 4))
            self.frame_audio.grid(row=6, column=0, columnspan=2, sticky="w", pady=(0, 12))
            self.chk_cookies.grid(row=7, column=0, columnspan=2, sticky="w")
            self.chk_subs.grid(row=8, column=0, columnspan=2, sticky="w", pady=(8, 0))
            self.chk_subs_descarga.grid(
                row=9, column=0, columnspan=2, sticky="w", pady=(8, 0))
            self.chk_archivo.grid(row=10, column=0, columnspan=2, sticky="w", pady=(8, 0))
=======
            self.chk_cookies.grid(row=5, column=0, columnspan=2, sticky="w")
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
        else:
            self.label_calidad.grid(row=1, column=0, sticky="w", pady=(0, 4))
            self.label_nav.grid(row=1, column=1, sticky="w", padx=(14, 0), pady=(0, 4))
            self.combo_calidad.grid(row=2, column=0, sticky="ew")
            self.combo_nav.grid(row=2, column=1, sticky="ew", padx=(14, 0))
<<<<<<< HEAD
            self.label_audio.grid(row=3, column=0, columnspan=2, sticky="w", pady=(14, 4))
            self.frame_audio.grid(row=4, column=0, columnspan=2, sticky="w")
            self.chk_cookies.grid(row=5, column=0, columnspan=2, sticky="w", pady=(14, 0))
            self.chk_subs.grid(row=6, column=0, columnspan=2, sticky="w", pady=(8, 0))
            self.chk_subs_descarga.grid(
                row=7, column=0, columnspan=2, sticky="w", pady=(8, 0))
            self.chk_archivo.grid(row=8, column=0, columnspan=2, sticky="w", pady=(8, 0))
=======
            self.chk_cookies.grid(row=3, column=0, columnspan=2, sticky="w", pady=(14, 0))
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)

        self.titulo_label.configure(font=(FUENTE, 17 if compacto else 20, "bold"))
        # El modo compacto apila los campos y ocupa más alto: la ventana no
        # debe poder encogerse por debajo de lo que pide el contenido.
        self.update_idletasks()
        self.minsize(int(490 * self._escala), self.main_frame.winfo_reqheight())

    # ------------------------------------------------------------------
    # Enlaces con el controlador
    # ------------------------------------------------------------------
    def bind_reproducir(self, callback):
        self._cb_reproducir = callback
        self.btn_play.configure(command=callback)

    def bind_pegar(self, callback):
        self._cb_pegar = callback
        self.btn_pegar.configure(command=callback)

    def bind_descargar(self, callback):
        self.btn_descargar.configure(command=callback)

<<<<<<< HEAD
    def bind_descargar_audio(self, callback):
        self.btn_descargar_audio.configure(command=callback)

    def bind_actualizar(self, callback):
        self.btn_actualizar.configure(command=callback)

    def bind_estado(self, callback):
        self._cb_estado = callback
        self.btn_estado.configure(command=callback)

    def bind_historial(self, callback):
        self._cb_historial = callback
        self.btn_historial.configure(command=callback)

    def bind_diagnostico(self, callback):
        self._cb_diagnostico = callback

    def habilitar_actualizar(self, habilitado):
        self.btn_actualizar.configure(state="normal" if habilitado else "disabled")

    def establecer_texto_actualizar(self, texto):
        self.btn_actualizar.configure(text=texto)

    def restaurar_texto_actualizar(self):
        self.btn_actualizar.configure(text=self._texto_actualizar_original)

    def elegir_carpeta_destino(self, inicial=None):
        if not inicial or not os.path.isdir(inicial):
            inicial = (os.path.expanduser("~/Videos")
                       if os.path.isdir(os.path.expanduser("~/Videos"))
                       else os.path.expanduser("~"))
=======
    def elegir_carpeta_destino(self):
        inicial = os.path.expanduser("~/Videos") if os.path.isdir(os.path.expanduser("~/Videos")) else os.path.expanduser("~")
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
        return filedialog.askdirectory(initialdir=inicial, title="Elegir carpeta de destino")

    def aplicar_config(self, config):
        """Restaura los ajustes guardados de la sesión anterior."""
        if not isinstance(config, dict):
            return
        if config.get("calidad") in self.combo_calidad['values']:
            self.calidad_var.set(config["calidad"])
        if config.get("formato_audio") in (_AUDIO_OPUS, _AUDIO_MP4, _AUDIO_MP3):
            self.formato_audio_var.set(config["formato_audio"])
        if config.get("navegador") in self.combo_nav['values']:
            self.navegador_var.set(config["navegador"])
        for var, clave in ((self.usar_cookies_var, "usar_cookies"),
                           (self.subtitulos_var, "subtitulos"),
                           (self.subtitulos_descarga_var, "subtitulos_descarga"),
                           (self.usar_archivo_var, "usar_archivo")):
            if clave in config:
                var.set(bool(config[clave]))
        self._carpeta_guardada = config.get("carpeta_destino") or None

    def obtener_config_actual(self):
        return {
            "calidad": self.calidad_var.get(),
            "formato_audio": self.formato_audio_var.get(),
            "navegador": self.navegador_var.get(),
            "usar_cookies": bool(self.usar_cookies_var.get()),
            "subtitulos": bool(self.subtitulos_var.get()),
            "subtitulos_descarga": bool(self.subtitulos_descarga_var.get()),
            "usar_archivo": bool(self.usar_archivo_var.get()),
            "carpeta_destino": getattr(self, "_carpeta_guardada", "") or "",
        }

    # ------------------------------------------------------------------
    # Estado / progreso
    # ------------------------------------------------------------------
    def establecer_estado(self, texto, tipo="info"):
        colores = {"info": ACCENT, "ok": OK, "error": ERROR, "neutro": FG_MUTED}
        self._lienzo_punto.itemconfig(self._punto, fill=colores.get(tipo, ACCENT))
        self.label_estado.configure(text=texto,
                                    foreground=FG if tipo in ("ok", "error") else FG_MUTED)

    def mostrar_estado_sistema(self, elementos, on_accion=None, refrescar=None):
        if getattr(self, "_ventana_estado", None) is not None:
            self._ventana_estado.destroy()
        self._ventana_estado = VentanaEstado(
            self, elementos, on_accion=on_accion, refrescar=refrescar)

    def mostrar_historial(self, entradas, on_cargar=None, on_limpiar=None):
        if getattr(self, "_ventana_historial", None) is not None:
            self._ventana_historial.destroy()
        self._ventana_historial = VentanaHistorial(
            self, entradas, on_cargar=on_cargar, on_limpiar=on_limpiar)

    def mostrar_diagnostico(self, texto):
        if getattr(self, "_ventana_diagnostico", None) is not None:
            self._ventana_diagnostico.destroy()
        self._ventana_diagnostico = VentanaDiagnostico(self, texto)

    def mostrar_lista_album(self, titulo, pistas, total, on_descargar, on_cancelar):
        """Muestra las canciones del álbum antes de empezar a descargar."""
        if self._ventana_album is not None:
            self._ventana_album.destroy()
            self._ventana_album = None
        self._ventana_album = VentanaAlbum(
            self, titulo, pistas, total, on_descargar, on_cancelar)

    def abrir_ventana_descarga(self, on_cancelar, audio=False):
        if self._ventana_descarga is not None:
            self._ventana_descarga.destroy()
        self._ventana_descarga = VentanaDescarga(self, on_cancelar, audio=audio)

    def actualizar_progreso_descarga(self, porcentaje, detalle=""):
        if self._ventana_descarga is not None:
            self._ventana_descarga.actualizar_progreso(porcentaje, detalle)

    def cerrar_ventana_descarga(self):
        if self._ventana_descarga is not None:
            self._ventana_descarga.destroy()
            self._ventana_descarga = None

    def habilitar_descarga(self, habilitado):
        estado = "normal" if habilitado else "disabled"
        self.btn_descargar.configure(state=estado)
        self.btn_descargar_audio.configure(state=estado)

    def _boton_descarga(self, audio):
        return self.btn_descargar_audio if audio else self.btn_descargar

    def establecer_texto_descarga(self, texto, audio=False):
        self._boton_descarga(audio).configure(text=texto)

    def restaurar_texto_descarga(self, audio=False):
        original = (self._texto_descargar_audio_original if audio
                    else self._texto_descargar_original)
        self._boton_descarga(audio).configure(text=original)

    def mostrar_notificacion(self, titulo, mensaje, tipo="info"):
        if self._toast_actual is not None:
            self._toast_actual.destroy()
        self._toast_actual = Toast(self, titulo, mensaje, tipo=tipo)

    # ------------------------------------------------------------------
    # Consultas del controlador
    # ------------------------------------------------------------------
    def mostrar_info(self, titulo, mensaje): messagebox.showinfo(titulo, mensaje)
    def obtener_url(self): return "" if self._placeholder_activo else self.url_entry.get().strip()

    def establecer_url(self, texto):
        self._placeholder_activo = False
        self.url_entry.configure(style="TEntry")
        self.url_entry.delete(0, tk.END)
        self.url_entry.insert(0, texto)
        if not texto:
            self._mostrar_placeholder()

    def obtener_calidad(self): return self.calidad_var.get()
    def obtener_formato_audio(self): return self.formato_audio_var.get()
    def obtener_usar_cookies(self): return self.usar_cookies_var.get()
    def obtener_navegador(self): return self.navegador_var.get()
    def obtener_subtitulos_descarga(self): return bool(self.subtitulos_descarga_var.get())
    def obtener_usar_archivo(self): return bool(self.usar_archivo_var.get())
    def obtener_carpeta_guardada(self): return getattr(self, "_carpeta_guardada", None)
    def guardar_carpeta(self, carpeta): self._carpeta_guardada = carpeta
    def obtener_texto_portapapeles(self): return self.clipboard_get()
    def copiar_texto(self, texto):
        try:
            self.clipboard_clear()
            self.clipboard_append(texto)
        except Exception:
            pass
    def mostrar_advertencia(self, titulo, mensaje): messagebox.showwarning(titulo, mensaje)
    def mostrar_error(self, titulo, mensaje): messagebox.showerror(titulo, mensaje)
    def ejecutar_en_hilo_principal(self, funcion): self.after(0, funcion)


class VentanaDescarga(tk.Toplevel):
    def __init__(self, master, on_cancelar, audio=False):
        super().__init__(master)
        self.title("Descargando")
        self.configure(bg=BG_CARD)
        self.resizable(False, False)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", on_cancelar)
        self.bind("<Escape>", lambda _e: on_cancelar())

        cont = ttk.Frame(self, style="Card.TFrame", padding=(24, 20))
        cont.pack(fill="both", expand=True)
        ttk.Label(cont, text="DESCARGANDO AUDIO" if audio else "DESCARGANDO VIDEO",
                  style="Section.TLabel").pack(anchor="w")

        self.pct_var = tk.StringVar(value="0%")
        ttk.Label(cont, textvariable=self.pct_var, style="Pct.TLabel").pack(anchor="w", pady=(8, 0))

        self.estado_var = tk.StringVar(value="Iniciando…")
        ttk.Label(cont, textvariable=self.estado_var, style="Status.TLabel").pack(anchor="w", pady=(0, 12))

        self.progressbar = ttk.Progressbar(cont, style="TProgressbar", maximum=100, mode="determinate")
        self.progressbar.pack(fill="x", pady=(0, 18))

        ttk.Button(cont, text="CANCELAR", style="Secondary.TButton",
                   command=on_cancelar, cursor="hand2").pack(fill="x")

        self.update_idletasks()
        ancho = max(360, self.winfo_reqwidth())
        self.geometry(f"{ancho}x{self.winfo_reqheight()}")
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() - self.winfo_width()) // 2
        y = master.winfo_y() + (master.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()

    def actualizar_progreso(self, porcentaje, detalle=""):
        self.progressbar["value"] = porcentaje
        self.pct_var.set(f"{porcentaje:.0f}%")
        if porcentaje >= 100:
            self.estado_var.set("Procesando archivo…")
        else:
            self.estado_var.set(detalle or "Descargando…")


class VentanaAlbum(tk.Toplevel):
    """Lista de canciones de un álbum, una lista o un canal de artista."""

    def __init__(self, master, titulo, pistas, total, on_descargar, on_cancelar):
        super().__init__(master)
        self._maestro = master
        self._on_descargar = on_descargar
        self._on_cancelar = on_cancelar
        self.title("Canciones")
        self.configure(bg=BG_CARD)
        self.resizable(False, True)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self._cancelar)
        self.bind("<Escape>", lambda _e: self._cancelar())

        cont = ttk.Frame(self, style="Card.TFrame", padding=(22, 18))
        cont.pack(fill="both", expand=True)

        ttk.Label(cont, text=titulo, style="Card.TLabel",
                  font=(FUENTE, 13, "bold"), wraplength=460,
                  justify="left").pack(anchor="w")
        resumen = f"{len(pistas)} canciones" + (f" · {total}" if total else "")
        ttk.Label(cont, text=resumen, style="Card.TLabel",
                  foreground=FG_MUTED, font=(FUENTE, 9)).pack(anchor="w", pady=(4, 12))

        marco = tk.Frame(cont, bg=ENTRY_BG, bd=0, highlightthickness=0)
        marco.pack(fill="both", expand=True)
        self.lista = tk.Listbox(
            marco, height=min(16, max(4, len(pistas))), width=54,
            bg=ENTRY_BG, fg=FG, bd=0, highlightthickness=0, activestyle="none",
            selectbackground=ENTRY_BG, selectforeground=FG,
            font=(FUENTE, 10), takefocus=0)
        barra = ttk.Scrollbar(marco, orient="vertical", command=self.lista.yview)
        self.lista.configure(yscrollcommand=barra.set)
        self.lista.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=8)
        barra.pack(side="right", fill="y")
        for pista in pistas:
            linea = f"{pista['indice']:02d}.  {pista['titulo']}"
            if pista.get("duracion"):
                linea += f"   ·   {pista['duracion']}"
            self.lista.insert(tk.END, linea)

        botones = ttk.Frame(cont, style="Card.TFrame")
        botones.pack(fill="x", pady=(16, 0))
        botones.columnconfigure(0, weight=1)
        botones.columnconfigure(1, weight=1)
        ttk.Button(botones, text="CANCELAR", style="Secondary.TButton",
                   command=self._cancelar, cursor="hand2").grid(
            row=0, column=0, sticky="ew")
        ttk.Button(botones, text="⬇  DESCARGAR TODO", style="Download.TButton",
                   command=self._confirmar, cursor="hand2").grid(
            row=0, column=1, sticky="ew", padx=(10, 0))

        self.update_idletasks()
        self.geometry(f"{max(500, self.winfo_reqwidth())}x{self.winfo_reqheight()}")
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() - self.winfo_width()) // 2
        y = master.winfo_y() + (master.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()

    def _cerrar(self):
        if getattr(self._maestro, "_ventana_album", None) is self:
            self._maestro._ventana_album = None
        self.destroy()

    def _cancelar(self):
        self._cerrar()
        if self._on_cancelar is not None:
            self._on_cancelar()

    def _confirmar(self):
        self._cerrar()
        if self._on_descargar is not None:
            self._on_descargar()


class VentanaEstado(tk.Toplevel):
    """Estado de las dependencias (mpv, yt-dlp, ffmpeg, Node, etc.)."""

    def __init__(self, master, elementos, on_accion=None, refrescar=None):
        super().__init__(master)
        self._on_accion = on_accion
        self._refrescar = refrescar
        self.title("Estado del sistema")
        self.configure(bg=BG_CARD)
        self.resizable(False, False)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self._cerrar)
        self.bind("<Escape>", lambda _e: self._cerrar())

        cont = ttk.Frame(self, style="Card.TFrame", padding=(22, 18))
        cont.pack(fill="both", expand=True)
        ttk.Label(cont, text="ESTADO DEL SISTEMA", style="Section.TLabel").pack(
            anchor="w", pady=(0, 12))

        texto = tk.Text(cont, width=62, height=max(8, len(elementos) * 3),
                        bg=ENTRY_BG, fg=FG, bd=0, highlightthickness=0,
                        font=(FUENTE, 10), wrap="word", state="disabled")
        texto.pack(fill="both", expand=True)
        for elemento in elementos:
            marca = "✓" if elemento.get("estado") == "Listo" else "•"
            texto.configure(state="normal")
            texto.insert(tk.END,
                         f"{marca} {elemento.get('nombre', '')} — "
                         f"{elemento.get('estado', '')}\n")
            texto.insert(tk.END, f"    {elemento.get('detalle', '')}\n\n")
            texto.configure(state="disabled")

        botones = ttk.Frame(cont, style="Card.TFrame")
        botones.pack(fill="x", pady=(14, 0))
        botones.columnconfigure(0, weight=1)
        botones.columnconfigure(1, weight=1)
        botones.columnconfigure(2, weight=1)
        accion = next((e.get("accion") for e in elementos if e.get("accion")), None)
        if accion:
            ttk.Button(botones, text="INSTALAR NODE", style="Download.TButton",
                       command=lambda: self._on_accion and self._on_accion(accion),
                       cursor="hand2").grid(row=0, column=0, sticky="ew")
        ttk.Button(botones, text="COMPROBAR OTRA VEZ", style="Secondary.TButton",
                   command=self._comprobar, cursor="hand2").grid(
            row=0, column=1, sticky="ew", padx=(10, 0))
        ttk.Button(botones, text="DIAGNÓSTICO", style="Secondary.TButton",
                   command=self._diagnostico, cursor="hand2").grid(
            row=0, column=2, sticky="ew", padx=(10, 0))
        ttk.Button(botones, text="CERRAR", style="Secondary.TButton",
                   command=self._cerrar, cursor="hand2").grid(
            row=1, column=0, columnspan=3, sticky="ew", pady=(10, 0))

        self.update_idletasks()
        ancho = max(520, self.winfo_reqwidth())
        self.geometry(f"{ancho}x{self.winfo_reqheight()}")
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() - self.winfo_width()) // 2
        y = master.winfo_y() + (master.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()

    def _cerrar(self):
        if getattr(self, "_maestro", None) is None:
            pass
        self.destroy()

    def _comprobar(self):
        self.destroy()
        if self._refrescar is not None:
            self._refrescar()

    def _diagnostico(self):
        callback = getattr(self.master, "_cb_diagnostico", None)
        self.destroy()
        if callback is not None:
            callback()


class VentanaHistorial(tk.Toplevel):
    """Historial de descargas y reproducciones anteriores."""

    def __init__(self, master, entradas, on_cargar=None, on_limpiar=None):
        super().__init__(master)
        self._on_cargar = on_cargar
        self._on_limpiar = on_limpiar
        self._entradas = entradas or []
        self.title("Historial")
        self.configure(bg=BG_CARD)
        self.resizable(False, False)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Escape>", lambda _e: self.destroy())

        cont = ttk.Frame(self, style="Card.TFrame", padding=(22, 18))
        cont.pack(fill="both", expand=True)
        ttk.Label(cont, text="HISTORIAL", style="Section.TLabel").pack(
            anchor="w", pady=(0, 12))

        self.lista = tk.Listbox(
            cont, width=62, height=min(16, max(4, len(self._entradas))),
            bg=ENTRY_BG, fg=FG, bd=0, highlightthickness=0, activestyle="none",
            selectbackground=ENTRY_BG, selectforeground=FG,
            font=(FUENTE, 10))
        self.lista.pack(fill="both", expand=True)
        if self._entradas:
            for entrada in self._entradas:
                titulo = entrada.get("titulo") or entrada.get("url", "")
                fecha = (entrada.get("fecha") or "").replace("T", " ")
                tipo = entrada.get("tipo") or ""
                self.lista.insert(tk.END, f"{fecha} · {tipo} · {titulo}")
        else:
            self.lista.insert(tk.END, "(sin historial todavía)")
        self.lista.bind("<Double-Button-1>", lambda _e: self._cargar())

        botones = ttk.Frame(cont, style="Card.TFrame")
        botones.pack(fill="x", pady=(14, 0))
        botones.columnconfigure(0, weight=1)
        botones.columnconfigure(1, weight=1)
        botones.columnconfigure(2, weight=1)
        ttk.Button(botones, text="CARGAR ENLACE", style="Download.TButton",
                   command=self._cargar, cursor="hand2").grid(
            row=0, column=0, sticky="ew")
        ttk.Button(botones, text="LIMPIAR", style="Secondary.TButton",
                   command=self._limpiar, cursor="hand2").grid(
            row=0, column=1, sticky="ew", padx=(10, 0))
        ttk.Button(botones, text="CERRAR", style="Secondary.TButton",
                   command=self.destroy, cursor="hand2").grid(
            row=0, column=2, sticky="ew", padx=(10, 0))

        self.update_idletasks()
        ancho = max(560, self.winfo_reqwidth())
        self.geometry(f"{ancho}x{self.winfo_reqheight()}")
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() - self.winfo_width()) // 2
        y = master.winfo_y() + (master.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()

    def _cargar(self):
        seleccion = self.lista.curselection()
        if not seleccion or not self._entradas:
            return
        indice = seleccion[0]
        if indice >= len(self._entradas):
            return
        url = self._entradas[indice].get("url")
        self.destroy()
        if url and self._on_cargar is not None:
            self._on_cargar(url)

    def _limpiar(self):
        self.destroy()
        if self._on_limpiar is not None:
            self._on_limpiar()


class VentanaDiagnostico(tk.Toplevel):
    """Texto de diagnóstico con las últimas líneas del registro."""

    def __init__(self, master, texto):
        super().__init__(master)
        self._texto = texto or ""
        self.title("Diagnóstico")
        self.configure(bg=BG_CARD)
        self.resizable(True, True)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Escape>", lambda _e: self.destroy())

        cont = ttk.Frame(self, style="Card.TFrame", padding=(22, 18))
        cont.pack(fill="both", expand=True)
        ttk.Label(cont, text="DIAGNÓSTICO", style="Section.TLabel").pack(
            anchor="w", pady=(0, 12))
        caja = tk.Text(cont, width=70, height=18, bg=ENTRY_BG, fg=FG, bd=0,
                       highlightthickness=0, font=(FUENTE, 9), wrap="word",
                       state="disabled")
        caja.pack(fill="both", expand=True)
        caja.configure(state="normal")
        caja.insert(tk.END, self._texto)
        caja.configure(state="disabled")

        botones = ttk.Frame(cont, style="Card.TFrame")
        botones.pack(fill="x", pady=(14, 0))
        botones.columnconfigure(0, weight=1)
        botones.columnconfigure(1, weight=1)
        ttk.Button(botones, text="COPIAR DIAGNÓSTICO", style="Download.TButton",
                   command=self._copiar, cursor="hand2").grid(
            row=0, column=0, sticky="ew")
        ttk.Button(botones, text="CERRAR", style="Secondary.TButton",
                   command=self.destroy, cursor="hand2").grid(
            row=0, column=1, sticky="ew", padx=(10, 0))

        self.update_idletasks()
        ancho = max(600, self.winfo_reqwidth())
        self.geometry(f"{ancho}x{self.winfo_reqheight()}")
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() - self.winfo_width()) // 2
        y = master.winfo_y() + (master.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()

    def _copiar(self):
        if hasattr(self.master, "copiar_texto"):
            self.master.copiar_texto(self._texto)


class Toast(tk.Toplevel):
    def __init__(self, master, titulo, mensaje, tipo="info", duracion_ms=4500):
        super().__init__(master)
        self.overrideredirect(True)
        self.attributes("-topmost", True)

        color_borde = ACCENT if tipo == "info" else ERROR
        cont = tk.Frame(self, bg=BG_CARD, highlightbackground=color_borde, highlightthickness=1, bd=0)
        cont.pack(fill="both", expand=True)
        tk.Frame(cont, bg=color_borde, width=4).pack(side="left", fill="y")

        caja = ttk.Frame(cont, style="Card.TFrame", padding=(14, 10))
        caja.pack(side="left", fill="both", expand=True)
        ttk.Label(caja, text=titulo, style="Card.TLabel",
                  font=(FUENTE, 10, "bold")).pack(anchor="w")
        ttk.Label(caja, text=mensaje, style="Card.TLabel",
                  wraplength=270, justify="left").pack(anchor="w", pady=(4, 0))

        self.update_idletasks()
        ancho, alto = self.winfo_reqwidth(), self.winfo_reqheight()
        pantalla = self.winfo_screenwidth()
        x = min(master.winfo_x() + master.winfo_width() - ancho - 24, pantalla - ancho - 24)
        y = master.winfo_y() + master.winfo_height() - alto - 24
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

        self.bind("<Button-1>", lambda _e: self.destroy())
        self.after(duracion_ms, self.destroy)
