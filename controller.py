"""
Controlador: conecta los eventos de la vista con la lógica del modelo.
"""
import functools
import traceback
from model import MPVModel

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
        self.view.bind_reproducir(self.reproducir_video)
        self.view.bind_pegar(self.pegar_url)
        self.view.bind_descargar(self.descargar_video)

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
            self.view.establecer_estado("Reproduciendo en mpv", "ok")
        else:
            self.view.establecer_estado("No se pudo reproducir", "error")
            self.view.mostrar_error("Error de ejecución", mensaje_error)

    def pegar_url(self):
        try:
            self.view.establecer_url(self.view.obtener_texto_portapapeles())
            self.view.establecer_estado("Enlace pegado, pulsa Reproducir", "neutro")
        except Exception:
            self.view.establecer_estado("No se pudo leer el portapapeles", "error")

    @_manejar_errores
    def descargar_video(self):
        url = self.view.obtener_url()
        if not url:
            self.view.mostrar_advertencia("Atención", "Por favor, pega una URL válida.")
            return
        carpeta = self.view.elegir_carpeta_destino()
        if not carpeta:
            return
        self.view.habilitar_descarga(False)
        self.view.establecer_texto_descarga("CONECTANDO…")
        self.view.establecer_estado("Preparando descarga…", "info")
        
        ok, resultado = self.model.descargar_video(
            url, self.view.obtener_calidad(), self.view.obtener_usar_cookies(),
            self.view.obtener_navegador(), carpeta,
            on_iniciado=self._on_descarga_iniciada,
            on_progreso=self._on_progreso_descarga,
            on_finalizado=self._on_descarga_finalizada,
        )
        if ok:
            self._proceso_descarga = resultado
        else:
            self.view.habilitar_descarga(True)
            self.view.restaurar_texto_descarga()
            self.view.establecer_estado("Error de descarga", "error")
            self.view.mostrar_error("Error de descarga", resultado)

    @_manejar_errores
    def cancelar_descarga(self):
        self.model.cancelar_descarga(self._proceso_descarga)
        self.view.cerrar_ventana_descarga()
        self.view.habilitar_descarga(True)
        self.view.restaurar_texto_descarga()

    def _en_hilo_principal_seguro(self, funcion):
        def envoltura():
            try:
                funcion()
            except Exception as e:
                self.view.mostrar_error("Error inesperado", f"{type(e).__name__}: {e}")
        self.view.ejecutar_en_hilo_principal(envoltura)

    def _on_descarga_iniciada(self):
        self._en_hilo_principal_seguro(lambda: (
            self.view.restaurar_texto_descarga(),
            self.view.abrir_ventana_descarga(self.cancelar_descarga)
        ))

    def _on_progreso_descarga(self, porcentaje):
        self._en_hilo_principal_seguro(lambda: self.view.actualizar_progreso_descarga(porcentaje))

    def _on_descarga_finalizada(self, ok, mensaje):
        def actualizar():
            self.view.habilitar_descarga(True)
            self.view.restaurar_texto_descarga()
            self.view.cerrar_ventana_descarga()
            titulo = "Descarga completada" if ok else "Error de descarga"
            urgencia = "normal" if ok else "critical"
            self.view.establecer_estado(mensaje, "ok" if ok else "error")
            if not self.model.enviar_notificacion_sistema(titulo, mensaje, urgencia=urgencia):
                self.view.mostrar_notificacion(titulo, mensaje, tipo="info" if ok else "error")
        self._en_hilo_principal_seguro(actualizar)

    def _on_error_temprano(self, detalle):
        def avisar():
            self.view.establecer_estado("mpv se cerró con error", "error")
            self.view.mostrar_error("MPV se cerró con error", f"Detalle:\n{detalle}")
        self._en_hilo_principal_seguro(avisar)