"""
Controlador: conecta los eventos de la vista con la lógica del modelo.
"""
import functools
import traceback
from model import (
    MPVModel, agregar_historial, cargar_config, estado_sistema, extraer_urls,
    guardar_config, leer_historial, limpiar_historial, obtener_diagnostico,
    registrar_log, refrescar_runtime_js,
)

def _manejar_errores(func):
    @functools.wraps(func)
    def envoltorio(self, *args, **kwargs):
        try:
            return func(self, *args, **kwargs)
        except Exception as e:
            traceback.print_exc()
            self.view.mostrar_error("Error inesperado", f"Ocurrió un error:\n\n{type(e).__name__}: {e}")
    return envoltorio

class MPVController:
    def __init__(self, view):
        self.view = view
        self.model = MPVModel()
        self._proceso_descarga = None
        self._descarga_audio = False
        self._cola = []                 # trabajos pendientes (cola/lote)
        self._trabajo_actual = None     # trabajo en curso (lectura/descarga)
        self._trabajo_en_curso = False
        self.view.aplicar_config(cargar_config())
        self.view.bind_reproducir(self.reproducir_video)
        self.view.bind_pegar(self.pegar_url)
        self.view.bind_descargar(self.descargar_video)
<<<<<<< HEAD
        self.view.bind_descargar_audio(self.descargar_audio)
        self.view.bind_actualizar(self.actualizar_ytdlp)
        self.view.bind_estado(self.mostrar_estado)
        self.view.bind_historial(self.mostrar_historial)
        self.view.bind_diagnostico(self.mostrar_diagnostico)
        registrar_log("App iniciada.")

    def _guardar_config(self):
        try:
            guardar_config(self.view.obtener_config_actual())
        except Exception:
            pass
=======
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)

    @_manejar_errores
    def reproducir_video(self):
        url = self.view.obtener_url()
        if not url:
            self.view.mostrar_advertencia("Atención", "Por favor, pega una URL válida.")
            self.view.establecer_estado("Pega un enlace para continuar", "error")
            return
        self.view.establecer_estado("Abriendo el reproductor…", "info")
        ok, mensaje_error = self.model.reproducir(
            url, self.view.obtener_calidad(), self.view.obtener_usar_cookies(),
            self.view.obtener_navegador(), on_error_temprano=self._on_error_temprano,
        )
        if ok:
            self._guardar_config()
            agregar_historial(url, "reproducir", "")
            registrar_log(f"REPRODUCIR url={url}")
            self.view.establecer_estado("Reproduciendo en mpv", "ok")
        else:
            self.view.establecer_estado("No se pudo reproducir", "error")
            self.view.mostrar_error("Error de ejecución", mensaje_error)

    def pegar_url(self):
        try:
            texto = self.view.obtener_texto_portapapeles()
            urls = extraer_urls(texto)
            if urls:
                self.view.establecer_url(urls[0])
                if len(urls) > 1:
                    self.view.establecer_estado(
                        f"{len(urls)} enlaces detectados; VIDEO/AUDIO los pone en cola",
                        "neutro")
                else:
                    self.view.establecer_estado("Enlace pegado, pulsa Reproducir", "neutro")
            else:
                self.view.establecer_url(texto)
                self.view.establecer_estado("Enlace pegado, pulsa Reproducir", "neutro")
        except Exception:
            self.view.establecer_estado("No se pudo leer el portapapeles", "error")

    @_manejar_errores
    def descargar_video(self):
        self._encolar_desde_campo(audio=False)

    @_manejar_errores
    def descargar_audio(self):
        """Si la URL es un álbum, primero muestra la lista de canciones."""
        self._encolar_desde_campo(audio=True)

    def _encolar_desde_campo(self, audio):
        texto = self.view.obtener_url()
        if not texto:
            self.view.mostrar_advertencia("Atención", "Por favor, pega una URL válida.")
            return
        urls = extraer_urls(texto) or [texto]
        carpeta = self.view.elegir_carpeta_destino(self.view.obtener_carpeta_guardada())
        if not carpeta:
            return
        self.view.guardar_carpeta(carpeta)
        self._guardar_config()
        trabajos = [{"audio": audio, "url": url, "carpeta": carpeta}
                    for url in urls]
        self._encolar(trabajos)

    def _encolar(self, trabajos):
        self._cola.extend(trabajos)
        if self._trabajo_en_curso:
            self.view.establecer_estado(
                f"En cola: {len(self._cola)} enlace(s)", "info")
        else:
            self._siguiente_cola()

    def _siguiente_cola(self):
        if self._trabajo_en_curso or not self._cola:
            return
        self._trabajo_en_curso = True
        self._trabajo_actual = self._cola.pop(0)
        self._iniciar_trabajo(self._trabajo_actual)

    def _terminar_trabajo(self):
        self._trabajo_actual = None
        self._trabajo_en_curso = False
        self._siguiente_cola()

    def _iniciar_trabajo(self, trabajo):
        self._descarga_audio = bool(trabajo.get("audio"))
        if self._descarga_audio:
            self.view.habilitar_descarga(False)
            self.view.establecer_texto_descarga("LEYENDO…", audio=True)
            self.view.establecer_estado("Leyendo la lista de canciones…", "info")
            threading.Thread(
                target=self._leer_lista_audio,
                args=(trabajo["url"], trabajo["carpeta"], trabajo),
                daemon=True).start()
        else:
            self._descargar(
                audio=False, url=trabajo["url"], carpeta=trabajo["carpeta"],
                trabajo=trabajo)

    def _leer_lista_audio(self, url, carpeta, trabajo=None):
        try:
            lista = self.model.obtener_lista(
                url, self.view.obtener_usar_cookies(), self.view.obtener_navegador())
        except Exception:
            traceback.print_exc()
            lista = None
        self._en_hilo_principal_seguro(
            lambda: self._ofrecer_lista_audio(url, carpeta, lista, trabajo))

    def _ofrecer_lista_audio(self, url, carpeta, lista, trabajo=None):
        self.view.habilitar_descarga(True)
        self.view.restaurar_texto_descarga(audio=True)
        if lista:
            self.view.establecer_estado(
                f"{len(lista['pistas'])} canciones encontradas", "neutro")
            self.view.mostrar_lista_album(
                lista["titulo"], lista["pistas"], lista["total"],
                on_descargar=lambda: self._descargar(
                    audio=True, url=url, carpeta=carpeta,
                    album=lista["titulo"], pestanas=lista.get("pestanas"),
                    trabajo=trabajo),
                on_cancelar=lambda: self._cancelar_trabajo(trabajo))
            return
        # Un solo vídeo (o no se pudo leer la lista): descarga directa.
        self._descargar(audio=True, url=url, carpeta=carpeta, trabajo=trabajo)

    def _cancelar_trabajo(self, trabajo=None):
        # La ventana de lista se cerró sin descargar: libera y sigue la cola.
        if trabajo is not None and self._trabajo_actual is not trabajo:
            self.view.establecer_estado("Descarga de audio cancelada", "neutro")
            return
        self.view.habilitar_descarga(True)
        self.view.restaurar_texto_descarga(audio=True)
        self.view.establecer_estado("Descarga de audio cancelada", "neutro")
        self._terminar_trabajo()

    def _descargar(self, audio, url=None, carpeta=None, album=None,
                   pestanas=None, trabajo=None):
        url = url or self.view.obtener_url()
        if not url:
            self.view.mostrar_advertencia("Atención", "Por favor, pega una URL válida.")
            return
        if carpeta is None:
            carpeta = self.view.elegir_carpeta_destino()
            if not carpeta:
                return
        self._descarga_audio = audio
        self.view.habilitar_descarga(False)
<<<<<<< HEAD
        self.view.establecer_texto_descarga("CONECTANDO…", audio=audio)
        self.view.establecer_estado(
            "Preparando descarga de audio…" if audio else "Preparando descarga…", "info")

        if audio:
            ok, resultado = self.model.descargar_audio(
                url, self.view.obtener_formato_audio(),
                self.view.obtener_usar_cookies(), self.view.obtener_navegador(),
                carpeta,
                on_iniciado=self._on_descarga_iniciada,
                on_progreso=self._on_progreso_descarga,
                on_finalizado=self._on_descarga_finalizada,
                on_cancelada=self._on_descarga_cancelada,
                album=album, pestanas=pestanas,
                usar_archivo=self.view.obtener_usar_archivo(),
            )
        else:
            ok, resultado = self.model.descargar_video(
                url, self.view.obtener_calidad(), self.view.obtener_usar_cookies(),
                self.view.obtener_navegador(), carpeta,
                on_iniciado=self._on_descarga_iniciada,
                on_progreso=self._on_progreso_descarga,
                on_finalizado=self._on_descarga_finalizada,
                on_cancelada=self._on_descarga_cancelada,
                subtitulos_descarga=self.view.obtener_subtitulos_descarga(),
                usar_archivo=self.view.obtener_usar_archivo(),
            )
=======
        self.view.establecer_texto_descarga("CONECTANDO…")
        self.view.establecer_estado("Preparando descarga…", "info")
        
        ok, resultado = self.model.descargar_video(
            url, self.view.obtener_calidad(), self.view.obtener_usar_cookies(),
            self.view.obtener_navegador(), carpeta,
            on_iniciado=self._on_descarga_iniciada,
            on_progreso=self._on_progreso_descarga,
            on_finalizado=self._on_descarga_finalizada,
        )
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
        if ok:
            self._proceso_descarga = resultado
        else:
            self.view.habilitar_descarga(True)
            self.view.restaurar_texto_descarga(audio=audio)
            self.view.establecer_estado("Error de descarga", "error")
<<<<<<< HEAD
            self.view.mostrar_error(
                "Error de descarga", resultado or "No se pudo iniciar la descarga.")
            registrar_log(f"ERROR descarga url={url}: {resultado}")
            self._terminar_trabajo()
=======
            self.view.mostrar_error("Error de descarga", resultado)
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)

    @_manejar_errores
    def cancelar_descarga(self):
        self._cola.clear()  # cancelar vacía también la cola pendiente
        self.model.cancelar_descarga(self._proceso_descarga)
        self.view.cerrar_ventana_descarga()
<<<<<<< HEAD
        self.view.establecer_texto_descarga("CANCELANDO…", audio=self._descarga_audio)
        self.view.establecer_estado("Cancelando la descarga…", "neutro")
=======
        self.view.habilitar_descarga(True)
        self.view.restaurar_texto_descarga()
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)

    def _en_hilo_principal_seguro(self, funcion):
        def envoltura():
            try:
                funcion()
            except Exception as e:
                self.view.mostrar_error("Error inesperado", f"{type(e).__name__}: {e}")
        self.view.ejecutar_en_hilo_principal(envoltura)

    def _on_descarga_iniciada(self):
        audio = self._descarga_audio
        self._en_hilo_principal_seguro(lambda: (
            self.view.restaurar_texto_descarga(audio=audio),
            self.view.abrir_ventana_descarga(self.cancelar_descarga, audio=audio)
        ))

    def _on_progreso_descarga(self, porcentaje, detalle=""):
        self._en_hilo_principal_seguro(
            lambda: self.view.actualizar_progreso_descarga(porcentaje, detalle))

<<<<<<< HEAD
    def _on_descarga_cancelada(self):
        audio = self._descarga_audio

        def actualizar():
            self._proceso_descarga = None
            self.view.cerrar_ventana_descarga()
            self.view.habilitar_descarga(True)
            self.view.restaurar_texto_descarga(audio=audio)
            self.view.establecer_estado("Descarga cancelada", "neutro")
            self.view.mostrar_notificacion(
                "Descarga cancelada", "La descarga se detuvo.", tipo="info")
            self._terminar_trabajo()
        self._en_hilo_principal_seguro(actualizar)

=======
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
    def _on_descarga_finalizada(self, ok, mensaje):
        audio = self._descarga_audio
        trabajo = self._trabajo_actual

        def actualizar():
            self.view.habilitar_descarga(True)
            self.view.restaurar_texto_descarga(audio=audio)
            self.view.cerrar_ventana_descarga()
            titulo = "Descarga completada" if ok else "Error de descarga"
            urgencia = "normal" if ok else "critical"
            self.view.establecer_estado(mensaje, "ok" if ok else "error")
            if ok and trabajo:
                agregar_historial(trabajo.get("url", ""),
                                  "audio" if audio else "video",
                                  trabajo.get("carpeta", ""))
            if not self.model.enviar_notificacion_sistema(titulo, mensaje, urgencia=urgencia):
                self.view.mostrar_notificacion(titulo, mensaje, tipo="info" if ok else "error")
            self._terminar_trabajo()
        self._en_hilo_principal_seguro(actualizar)

<<<<<<< HEAD
    @_manejar_errores
    def actualizar_ytdlp(self):
        self.view.habilitar_actualizar(False)
        self.view.establecer_texto_actualizar("↻  0%")
        self.view.establecer_estado("Descargando la última versión de yt-dlp…", "info")

        def trabajo():
            try:
                ok, mensaje = self.model.actualizar_ytdlp(on_progreso=self._on_progreso_ytdlp)
            except Exception as e:
                traceback.print_exc()
                ok, mensaje = False, f"{type(e).__name__}: {e}"
            self._en_hilo_principal_seguro(lambda: self._fin_actualizar(ok, mensaje))

        threading.Thread(target=trabajo, daemon=True).start()

    def _on_progreso_ytdlp(self, porcentaje):
        self._en_hilo_principal_seguro(lambda: (
            self.view.establecer_texto_actualizar(f"↻  {porcentaje}%"),
            self.view.establecer_estado(f"Descargando yt-dlp… {porcentaje}%", "info"),
        ))

    def mostrar_estado(self):
        self.view.establecer_estado("Comprobando dependencias…", "info")

        def trabajo():
            refrescar_runtime_js()
            elementos = estado_sistema()
            self._en_hilo_principal_seguro(lambda: self.view.mostrar_estado_sistema(
                elementos, on_accion=MPVModel.abrir_enlace,
                refrescar=self.mostrar_estado))

        threading.Thread(target=trabajo, daemon=True).start()

    def mostrar_historial(self):
        self.view.mostrar_historial(
            leer_historial(),
            on_cargar=self._cargar_historial, on_limpiar=self._limpiar_historial)

    def _cargar_historial(self, url):
        self.view.establecer_url(url)
        self.view.establecer_estado("Enlace cargado desde el historial", "neutro")

    def _limpiar_historial(self):
        limpiar_historial()
        self.view.establecer_estado("Historial borrado", "neutro")

    def mostrar_diagnostico(self):
        self.view.establecer_estado("Preparando diagnóstico…", "info")

        def trabajo():
            texto = obtener_diagnostico()
            self._en_hilo_principal_seguro(
                lambda: self.view.mostrar_diagnostico(texto))

        threading.Thread(target=trabajo, daemon=True).start()

    def _fin_actualizar(self, ok, mensaje):
        self.view.habilitar_actualizar(True)
        self.view.restaurar_texto_actualizar()
        self.view.establecer_estado(mensaje, "ok" if ok else "error")
        self.view.mostrar_notificacion(
            "yt-dlp actualizado" if ok else "No se pudo actualizar yt-dlp",
            mensaje, tipo="info" if ok else "error")

=======
>>>>>>> parent of d30a4bc (Repro y descarga con yt-dlp portable, subs ES y aviso runtime JS)
    def _on_error_temprano(self, detalle):
        registrar_log(f"ERROR mpv: {detalle}")

        def avisar():
            self.view.establecer_estado("mpv se cerrar con error", "error")
            self.view.mostrar_error("MPV se cerró con error", f"Detalle:\n{detalle}")
        self._en_hilo_principal_seguro(avisar)