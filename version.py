"""Huella del código de la API: si cambia, la interfaz sabe que debe reiniciar la API.

Se calcula con el contenido de api.py y de los módulos de mdk/. No incluye
promociones.toml porque ese archivo se vuelve a leer en cada consulta.
"""
import hashlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def version_codigo():
    h = hashlib.sha256()
    for archivo in sorted([RAIZ / 'api.py', *(RAIZ / 'mdk').glob('*.py')]):
        h.update(archivo.name.encode())
        h.update(archivo.read_bytes())
    return h.hexdigest()[:12]
