# -*- mode: python ; coding: utf-8 -*-
"""Compila `yt-dlp.exe` con curl_cffi incluido (soporte --impersonate).

El binario oficial de yt-dlp no lleva curl_cffi, así que en los sitios
protegidos por Cloudflare (Pornhub y agregadores pequeños) no puede usar
`--impersonate` y la extracción falla. Este build sí lo trae.
"""
import importlib.util
import pathlib
import sysconfig

from PyInstaller.utils.hooks import collect_all

datas = []
binaries = []
hiddenimports = [
    'yt_dlp', 'curl_cffi', 'curl_cffi.requests', 'cffi', '_cffi_backend',
    'yt_dlp.compat._legacy', 'yt_dlp.compat._deprecated',
    'yt_dlp.utils._legacy', 'yt_dlp.utils._deprecated',
    # mutagen: incrustar carátula en Opus/M4A (yt-dlp lo importa opcional).
    'mutagen',
]
for paquete in ('cffi', 'curl_cffi', 'yt_dlp', 'mutagen'):
    datos, binarios, ocultos = collect_all(paquete)
    datas += datos
    binaries += binarios
    hiddenimports += ocultos

# curl_cffi trae libcurl en una carpeta hermana (curl_cffi.libs) que
# collect_all no ve; sin estas DLLs el _wrapper.pyd no carga y yt-dlp se
# queda sin --impersonate.
_especificacion = importlib.util.find_spec('curl_cffi')
if _especificacion and _especificacion.origin:
    _libs = pathlib.Path(_especificacion.origin).parent.parent / 'curl_cffi.libs'
    binaries += [(str(dll), '.') for dll in _libs.glob('*.dll')]

# Con el Python de este equipo, los .pyd que piden python3t.dll se resuelven
# con el shim que instala CPython en abi3t-compat; dentro del exe hay que
# copiarlo o el _wrapper de curl_cffi no carga.
_base = sysconfig.get_config_var('installed_base')
if _base:
    _shim = pathlib.Path(_base) / 'abi3t-compat' / 'python3t.dll'
    if _shim.is_file():
        binaries.append((str(_shim), '.'))

a = Analysis(
    ['ytdlp_portable.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='yt-dlp',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)