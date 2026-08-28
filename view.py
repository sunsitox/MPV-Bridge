"""
Vista: construye la interfaz gráfica (Tkinter/ttk).
"""
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

BG = "#1e1f29"
BG_CARD = "#282a3a"
FG = "#eceff4"
FG_MUTED = "#9aa0b4"
ACCENT = "#7c5cff"
ACCENT_HOVER = "#6a4bf0"
ENTRY_BG = "#32344a"
BORDER = "#3d3f56"
BREAKPOINT_ANCHO = 560

class MPVView(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MPV Launcher")
        self.geometry("620x520")
        self.minsize(360, 460)
        self.resizable(True, True)
        self.configure(bg=BG)
        self._modo_compacto = None
        self._configurar_estilos()
        self._construir_widgets()
        self.bind("<Configure>", self._on_resize)
        self._aplicar_modo(compacto=False)

    def _configurar_estilos(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=BG_CARD)
        style.configure("TLabel", background=BG, foreground=FG, font=("Helvetica", 10))
        style.configure("Card.TLabel", background=BG_CARD, foreground=FG, font=("Helvetica", 10))
        style.configure("Title.TLabel", background=BG, foreground=FG, font=("Helvetica", 17, "bold"))
        style.configure("Subtitle.TLabel", background=BG, foreground=FG_MUTED, font=("Helvetica", 10))
        style.configure("Section.TLabel", background=BG_CARD, foreground=ACCENT, font=("Helvetica", 10, "bold"))
        style.configure("TEntry", fieldbackground=ENTRY_BG, foreground=FG, insertcolor=FG, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER, borderwidth=1, padding=8)
        style.configure("TCheckbutton", background=BG_CARD, foreground=FG, font=("Helvetica", 10))
        style.map("TCheckbutton", background=[("active", BG_CARD)])
        style.configure("TCombobox", fieldbackground=ENTRY_BG, background=ENTRY_BG, foreground=FG, arrowcolor=FG, bordercolor=BORDER, padding=6)
        style.map("TCombobox", fieldbackground=[("readonly", ENTRY_BG)], foreground=[("readonly", FG)])
        style.configure("Secondary.TButton", background=ENTRY_BG, foreground=FG, borderwidth=0, font=("Helvetica", 9, "bold"), padding=8)
        style.map("Secondary.TButton", background=[("active", BORDER)])
        style.configure("Play.TButton", background=ACCENT, foreground="white", borderwidth=0, font=("Helvetica", 12, "bold"), padding=12)
        style.map("Play.TButton", background=[("active", ACCENT_HOVER)])
        style.configure("Download.TButton", background=ENTRY_BG, foreground=FG, borderwidth=0, font=("Helvetica", 10, "bold"), padding=12)
        style.map("Download.TButton", background=[("active", BORDER)])
        style.configure("TProgressbar", troughcolor=ENTRY_BG, background=ACCENT, bordercolor=BG, lightcolor=ACCENT, darkcolor=ACCENT)

    def _construir_widgets(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.main_frame = ttk.Frame(self, padding=25)
        self.main_frame.grid(row=0, column=0, sticky="nsew")
        self.main_frame.columnconfigure(0, weight=1)

        header = ttk.Frame(self.main_frame)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        header.columnconfigure(0, weight=1)
        self.titulo_label = ttk.Label(header, text="▶  MPV Launcher", style="Title.TLabel")
        self.titulo_label.grid(row=0, column=0, sticky="w")
        self.subtitulo_label = ttk.Label(header, text="Pega un enlace de video o playlist y dale play.", style="Subtitle.TLabel")
        self.subtitulo_label.grid(row=1, column=0, sticky="w", pady=(2, 0))

        self.frame_url = ttk.Frame(self.main_frame)
        self.frame_url.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        self.frame_url.columnconfigure(0, weight=1)
        self.url_entry = ttk.Entry(self.frame_url, font=('Helvetica', 11))
        self.btn_pegar = ttk.Button(self.frame_url, text="PEGAR", style="Secondary.TButton")

        self.frame_config = ttk.Frame(self.main_frame, style="Card.TFrame", padding=18)
        self.frame_config.grid(row=2, column=0, sticky="ew", pady=(0, 25))
        self.frame_config.columnconfigure(0, weight=1)
        self.frame_config.columnconfigure(1, weight=1)
        ttk.Label(self.frame_config, text="PARÁMETROS", style="Section.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))

        self.calidad_var = tk.StringVar(value="720p (Recomendado para Audios)")
        self.usar_cookies_var = tk.BooleanVar(value=False)
        self.navegador_var = tk.StringVar(value="Brave")

        self.label_calidad = ttk.Label(self.frame_config, text="Calidad máxima", style="Card.TLabel")
        self.combo_calidad = ttk.Combobox(self.frame_config, textvariable=self.calidad_var, state="readonly")
        self.combo_calidad['values'] = ("720p (Recomendado para Audios)", "1080p (FHD)", "Máxima Calidad")

        self.chk_cookies = ttk.Checkbutton(self.frame_config, text="Usar cookies (activar solo si el video pide verificación)", variable=self.usar_cookies_var)

        self.label_nav = ttk.Label(self.frame_config, text="Navegador habitual", style="Card.TLabel")
        self.combo_nav = ttk.Combobox(self.frame_config, textvariable=self.navegador_var, state="readonly")
        self.combo_nav['values'] = ("Brave", "Chrome", "Firefox", "Edge")

        self.btn_play = ttk.Button(self.main_frame, text="▶   REPRODUCIR VIDEO", style="Play.TButton")
        self.btn_play.grid(row=3, column=0, sticky="ew", ipady=6, pady=(0, 10))

        self._texto_descargar_original = "⬇  DESCARGAR VIDEO"
        self.btn_descargar = ttk.Button(self.main_frame, text=self._texto_descargar_original, style="Download.TButton")
        self.btn_descargar.grid(row=4, column=0, sticky="ew", ipady=4)

        self._ventana_descarga = None
        self._toast_actual = None

    def _on_resize(self, event):
        if event.widget is not self:
            return
        compacto = self.winfo_width() < BREAKPOINT_ANCHO
        if compacto != self._modo_compacto:
            self._aplicar_modo(compacto)

    def _aplicar_modo(self, compacto):
        self._modo_compacto = compacto
        for w in (self.url_entry, self.btn_pegar):
            w.grid_forget()
        if compacto:
            self.url_entry.grid(row=0, column=0, columnspan=2, sticky="ew", ipady=6, pady=(0, 8))
            self.btn_pegar.grid(row=1, column=0, columnspan=2, sticky="ew")
        else:
            self.url_entry.grid(row=0, column=0, sticky="ew", ipady=6, padx=(0, 10))
            self.btn_pegar.grid(row=0, column=1, sticky="e")

        for w in (self.label_calidad, self.combo_calidad, self.chk_cookies, self.label_nav, self.combo_nav):
            w.grid_forget()
        if compacto:
            self.label_calidad.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 4))
            self.combo_calidad.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 12))
            self.chk_cookies.grid(row=3, column=0, columnspan=2, sticky="w", pady=(0, 12))
            self.label_nav.grid(row=4, column=0, columnspan=2, sticky="w", pady=(0, 4))
            self.combo_nav.grid(row=5, column=0, columnspan=2, sticky="ew")
        else:
            self.label_calidad.grid(row=1, column=0, sticky="w", pady=6)
            self.combo_calidad.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=6)
            self.chk_cookies.grid(row=2, column=0, columnspan=2, sticky="w", pady=(14, 6))
            self.label_nav.grid(row=3, column=0, sticky="w", pady=6)
            self.combo_nav.grid(row=3, column=1, sticky="w", padx=(10, 0), pady=6)

        self.titulo_label.configure(font=("Helvetica", 15 if compacto else 17, "bold"))

    def bind_reproducir(self, callback): self.btn_play.configure(command=callback)
    def bind_pegar(self, callback): self.btn_pegar.configure(command=callback)
    def bind_descargar(self, callback): self.btn_descargar.configure(command=callback)

    def elegir_carpeta_destino(self):
        inicial = os.path.expanduser("~/Videos") if os.path.isdir(os.path.expanduser("~/Videos")) else os.path.expanduser("~")
        return filedialog.askdirectory(initialdir=inicial, title="Elegir carpeta de destino")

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

    def mostrar_info(self, titulo, mensaje): messagebox.showinfo(titulo, mensaje)
    def obtener_url(self): return self.url_entry.get().strip()
    def establecer_url(self, texto):
        self.url_entry.delete(0, tk.END)
        self.url_entry.insert(0, texto)
    def obtener_calidad(self): return self.calidad_var.get()
    def obtener_usar_cookies(self): return self.usar_cookies_var.get()
    def obtener_navegador(self): return self.navegador_var.get()
    def obtener_texto_portapapeles(self): return self.clipboard_get()
    def mostrar_advertencia(self, titulo, mensaje): messagebox.showwarning(titulo, mensaje)
    def mostrar_error(self, titulo, mensaje): messagebox.showerror(titulo, mensaje)
    def ejecutar_en_hilo_principal(self, funcion): self.after(0, funcion)


class VentanaDescarga(tk.Toplevel):
    def __init__(self, master, on_cancelar):
        super().__init__(master)
        self.title("Descargando…")
        self.geometry("380x170")
        self.resizable(False, False)
        self.configure(bg=BG_CARD)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", on_cancelar)
        
        cont = ttk.Frame(self, style="Card.TFrame", padding=20)
        cont.pack(fill="both", expand=True)
        ttk.Label(cont, text="⬇  Descargando video", style="Section.TLabel").pack(anchor="w")
        
        self.estado_var = tk.StringVar(value="Iniciando…")
        ttk.Label(cont, textvariable=self.estado_var, style="Card.TLabel").pack(anchor="w", pady=(10, 8))
        
        self.progressbar = ttk.Progressbar(cont, style="TProgressbar", maximum=100, mode="determinate")
        self.progressbar.pack(fill="x", pady=(0, 18))
        
        ttk.Button(cont, text="CANCELAR", style="Secondary.TButton", command=on_cancelar).pack(fill="x")
        
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() - self.winfo_width()) // 2
        y = master.winfo_y() + (master.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    def actualizar_progreso(self, porcentaje):
        self.progressbar["value"] = porcentaje
        self.estado_var.set(f"Descargando… {porcentaje:.0f}%")


class Toast(tk.Toplevel):
    def __init__(self, master, titulo, mensaje, tipo="info", duracion_ms=4500):
        super().__init__(master)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        
        color_borde = ACCENT if tipo == "info" else "#e05561"
        cont = tk.Frame(self, bg=BG_CARD, highlightbackground=color_borde, highlightthickness=2, bd=0)
        cont.pack(fill="both", expand=True)
        
        ttk.Label(cont, text=titulo, style="Section.TLabel").pack(anchor="w", padx=16, pady=(12, 2))
        ttk.Label(cont, text=mensaje, style="Card.TLabel", wraplength=280, justify="left").pack(anchor="w", padx=16, pady=(0, 14))
        
        self.update_idletasks()
        ancho, alto = 320, self.winfo_reqheight()
        x = master.winfo_x() + master.winfo_width() - ancho - 24
        y = master.winfo_y() + master.winfo_height() - alto - 24
        self.geometry(f"{ancho}x{alto}+{max(x, 0)}+{max(y, 0)}")
        self.after(duracion_ms, self.destroy)