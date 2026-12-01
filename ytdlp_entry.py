"""
Punto de entrada del ejecutable portátil yt-dlp que usa mpv (script ytdl_hook).

PyInstaller lo compila como `yt-dlp.exe` (Windows) / `yt-dlp` (Linux) para que
el reproductor pueda resolver enlaces de YouTube sin depender del PATH.
"""
import sys

from yt_dlp import main

if __name__ == "__main__":
    sys.exit(main())
