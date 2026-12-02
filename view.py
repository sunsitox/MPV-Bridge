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

        ancho, alto = int(640 * self._escala), int(600 * self._escala)
        x = max(0, (self.winfo_screenwidth() - ancho) // 2)
        y = max(0, (self.winfo_screenheight() - alto) // 3)
        self.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.minsize(int(490 * self._escala), int(560 * self._escala))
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

        self._texto_actualizar_original = "↻  yt-dlp"
        self.btn_actualizar = ttk.Button(
            header, text=self._texto_actualizar_original,
            style="Secondary.TButton", cursor="hand2")
        self.btn_actualizar.grid(row=0, column=1, rowspan=2, sticky="e", padx=(12, 0))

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
        self.subtitulos_var = tk.BooleanVar(value=True)
        self.navegador_var = tk.StringVar(value="Brave")

        self.label_calidad = ttk.Label(self.frame_config, text="CALIDAD", style="Field.TLabel")
        self.combo_calidad = ttk.Combobox(self.frame_config, textvariable=self.calidad_var,
                                          state="readonly", cursor="hand2")
        self.combo_calidad['values'] = ("720p (Recomendado para Audios)", "1080p (FHD)", "Máxima Calidad")

        self.label_nav = ttk.Label(self.frame_config, text="NAVEGADOR (COOKIES)", style="Field.TLabel")
        self.combo_nav = ttk.Combobox(self.frame_config, textvariable=self.navegador_var,
                                      state="readonly", cursor="hand2")
        self.combo_nav['values'] = ("Brave", "Chrome", "Firefox", "Edge")

        self.chk_cookies = ttk.Checkbutton(
            self.frame_config,
            text="Usar cookies del navegador (solo si el video pide verificación)",
            variable=self.usar_cookies_var, cursor="hand2")

        self.chk_subs = ttk.Checkbutton(
            self.frame_config,
            text="Mostrar subtítulos si el video los tiene (español, luego inglés)",
            variable=self.subtitulos_var, cursor="hand2")

        # --- Acciones -------------------------------------------------
        self.btn_play = ttk.Button(self.main_frame, text="▶   REPRODUCIR VIDEO",
                                   style="Play.TButton", cursor="hand2")
        self.btn_play.grid(row=4, column=0, sticky="ew", pady=(0, 10))

        self._texto_descargar_original = "⬇  DESCARGAR VIDEO"
        self.btn_descargar = ttk.Button(self.main_frame, text=self._texto_descargar_original,
                                        style="Download.TButton", cursor="hand2")
        self.btn_descargar.grid(row=5, column=0, sticky="ew")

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
                  self.combo_nav, self.chk_cookies, self.chk_subs):
            w.grid_forget()
        if compacto:
            self.label_calidad.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 4))
            self.combo_calidad.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 12))
            self.label_nav.grid(row=3, column=0, columnspan=2, sticky="w", pady=(0, 4))
            self.combo_nav.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0, 12))
            self.chk_cookies.grid(row=5, column=0, columnspan=2, sticky="w")
            self.chk_subs.grid(row=6, column=0, columnspan=2, sticky="w", pady=(8, 0))
        else:
            self.label_calidad.grid(row=1, column=0, sticky="w", pady=(0, 4))
            self.label_nav.grid(row=1, column=1, sticky="w", padx=(14, 0), pady=(0, 4))
            self.combo_calidad.grid(row=2, column=0, sticky="ew")
            self.combo_nav.grid(row=2, column=1, sticky="ew", padx=(14, 0))
            self.chk_cookies.grid(row=3, column=0, columnspan=2, sticky="w", pady=(14, 0))
            self.chk_subs.grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))

        self.titulo_label.configure(font=(FUENTE, 17 if compacto else 20, "bold"))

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

    def bind_actualizar(self, callback):
        self.btn_actualizar.configure(command=callback)

    def habilitar_actualizar(self, habilitado):
        self.btn_actualizar.configure(state="normal" if habilitado else "disabled")

    def establecer_texto_actualizar(self, texto):
        self.btn_actualizar.configure(text=texto)

    def restaurar_texto_actualizar(self):
        self.btn_actualizar.configure(text=self._texto_actualizar_original)

    def elegir_carpeta_destino(self):
        inicial = os.path.expanduser("~/Videos") if os.path.isdir(os.path.expanduser("~/Videos")) else os.path.expanduser("~")
        return filedialog.askdirectory(initialdir=inicial, title="Elegir carpeta de destino")

    # ------------------------------------------------------------------
    # Estado / progreso
    # ------------------------------------------------------------------
    def establecer_estado(self, texto, tipo="info"):
        colores = {"info": ACCENT, "ok": OK, "error": ERROR, "neutro": FG_MUTED}
        self._lienzo_punto.itemconfig(self._punto, fill=colores.get(tipo, ACCENT))
        self.label_estado.configure(text=texto,
                                    foreground=FG if tipo in ("ok", "error") else FG_MUTED)

    def abrir_ventana_descarga(self, on_cancelar):
        if self._ventana_descarga is not None:
            self._ventana_descarga.destroy()
        self._ventana_descarga = VentanaDescarga(self, on_cancelar)

    def actualizar_progreso_descarga(self, porcentaje):
        if self._ventana_descarga is not None:
            self._ventana_descarga.actualizar_progreso(porcentaje)

    def cerrar_ventana_descarga(self):
        if self._ventana_descarga is not None:
            self._ventana_descarga.destroy()
            self._ventana_descarga = None

    def habilitar_descarga(self, habilitado):
        self.btn_descargar.configure(state="normal" if habilitado else "disabled")

    def establecer_texto_descarga(self, texto):
        self.btn_descargar.configure(text=texto)

    def restaurar_texto_descarga(self):
        self.btn_descargar.configure(text=self._texto_descargar_original)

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
    def obtener_usar_cookies(self): return self.usar_cookies_var.get()
    def obtener_subtitulos(self): return self.subtitulos_var.get()
    def obtener_navegador(self): return self.navegador_var.get()
    def obtener_texto_portapapeles(self): return self.clipboard_get()
    def mostrar_advertencia(self, titulo, mensaje): messagebox.showwarning(titulo, mensaje)
    def mostrar_error(self, titulo, mensaje): messagebox.showerror(titulo, mensaje)
    def ejecutar_en_hilo_principal(self, funcion): self.after(0, funcion)


class VentanaDescarga(tk.Toplevel):
    def __init__(self, master, on_cancelar):
        super().__init__(master)
        self.title("Descargando")
        self.configure(bg=BG_CARD)
        self.resizable(False, False)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", on_cancelar)
        self.bind("<Escape>", lambda _e: on_cancelar())

        cont = ttk.Frame(self, style="Card.TFrame", padding=(24, 20))
        cont.pack(fill="both", expand=True)
        ttk.Label(cont, text="DESCARGANDO VIDEO", style="Section.TLabel").pack(anchor="w")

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

    def actualizar_progreso(self, porcentaje):
        self.progressbar["value"] = porcentaje
        self.pct_var.set(f"{porcentaje:.0f}%")
        self.estado_var.set("Descargando…" if porcentaje < 100 else "Procesando archivo…")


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
