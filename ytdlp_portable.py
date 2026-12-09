"""Entrada del yt-dlp portátil que acompaña a la app.

Se compila con PyInstaller para obtener un `yt-dlp.exe` que sí incluye
curl_cffi (el binario oficial no lo trae). Sin curl_cffi, yt-dlp no puede
usar `--impersonate` y los sitios protegidos por Cloudflare (Pornhub,
foros y agregadores pequeños) fallan al extraer el video.
"""
import sys

from yt_dlp import main


if __name__ == "__main__":
    sys.exit(main())