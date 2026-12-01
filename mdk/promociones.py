"""Promociones de la escuela, leídas desde ``promociones.toml``.

La escuela edita ese archivo (en GitHub) sin tocar el código. Aquí se valida
y se convierte en textos para el chatbot. Si el archivo tiene un error, el
chatbot sigue funcionando: no ofrece promociones, deriva a WhatsApp, y la
pestaña «Monitoreo» muestra el aviso para corregirlo.
"""
import tomllib
from datetime import date
from pathlib import Path

from .conocimiento import ESCUELA

RUTA = Path(__file__).resolve().parent.parent / 'promociones.toml'
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre',
         'octubre', 'noviembre', 'diciembre']
CAMPOS = {'nombre': str, 'inicio': date, 'fin': date, 'solo_nuevo_ingreso': bool,
          'inscripcion_gratis': bool, 'colegiatura_2x1': bool, 'descuento_uniforme': int}

_cache = {'mtime': None, 'promociones': [], 'error': None}


def _validar(datos):
    lista = datos.get('promocion')
    if not isinstance(lista, list):
        raise ValueError('No encontré ningún bloque [[promocion]].')
    promos = []
    for n, p in enumerate(lista, 1):
        for campo, tipo in CAMPOS.items():
            if campo not in p:
                raise ValueError(f'A la promoción {n} le falta el campo «{campo}».')
            valor = p[campo]
            if tipo is int and isinstance(valor, float) and valor.is_integer():
                valor = p[campo] = int(valor)
            if not isinstance(valor, tipo) or (tipo is int and isinstance(valor, bool)):
                ejemplo = {str: '"texto"', date: '2026-11-01', bool: 'true o false', int: '25'}[tipo]
                raise ValueError(f'En la promoción {n}, «{campo}» debe escribirse como {ejemplo}.')
        if p['fin'] < p['inicio']:
            raise ValueError(f'En la promoción {n}, la fecha «fin» es anterior a «inicio».')
        if not 0 <= p['descuento_uniforme'] <= 100:
            raise ValueError(f'En la promoción {n}, «descuento_uniforme» debe estar entre 0 y 100.')
        p.setdefault('nota', '')
        promos.append(p)
    return promos


def cargar(ruta=None):
    """Lee el archivo (solo si cambió) y devuelve (promociones, error)."""
    ruta = Path(ruta or RUTA)
    try:
        mtime = ruta.stat().st_mtime
        if _cache['mtime'] != (ruta, mtime):
            with open(ruta, 'rb') as f:
                _cache['promociones'] = _validar(tomllib.load(f))
            _cache.update(mtime=(ruta, mtime), error=None)
    except FileNotFoundError:
        _cache.update(mtime=None, promociones=[], error='No existe el archivo promociones.toml.')
    except tomllib.TOMLDecodeError as exc:
        _cache.update(mtime=None, promociones=[], error=f'El archivo promociones.toml tiene un error de formato: {exc}.')
    except ValueError as exc:
        _cache.update(mtime=None, promociones=[], error=f'promociones.toml: {exc}')
    return _cache['promociones'], _cache['error']


def vigente(dia, ruta=None):
    """Promoción activa en esa fecha (o None)."""
    promos, _ = cargar(ruta)
    for p in promos:
        if p['inicio'] <= dia <= p['fin']:
            return p
    return None


def del_mes(anio, mes, ruta=None):
    """Promoción que está activa en algún día de ese mes (o None)."""
    import calendar
    primero = date(anio, mes, 1)
    ultimo = date(anio, mes, calendar.monthrange(anio, mes)[1])
    promos, _ = cargar(ruta)
    for p in promos:
        if p['inicio'] <= ultimo and p['fin'] >= primero:
            return p
    return None


def fecha_texto(d):
    return f'{d.day} de {MESES[d.month - 1]} de {d.year}'


def montos(p):
    c = ESCUELA['costos']
    inscripcion = 0 if p['inscripcion_gratis'] else c['inscripcion']
    uniforme = round(c['uniforme'] * (1 - p['descuento_uniforme'] / 100))
    return {'inscripcion': inscripcion, 'mensualidad': c['mensualidad'], 'uniforme': uniforme,
            'total': inscripcion + c['mensualidad'] + uniforme}


def beneficios(p):
    """«inscripción gratis, segundo mes gratis y 25 % de descuento en el uniforme ($750)»."""
    m = montos(p)
    partes = []
    if p['inscripcion_gratis']:
        partes.append('inscripción gratis')
    if p['colegiatura_2x1']:
        partes.append('2×1 en colegiatura (pagas el primer mes y el siguiente es gratis)')
    if p['descuento_uniforme']:
        partes.append(f"{p['descuento_uniforme']} % de descuento en el uniforme (${m['uniforme']:,})")
    if not partes:
        return ''
    return partes[0] if len(partes) == 1 else ', '.join(partes[:-1]) + ' y ' + partes[-1]


def texto_completo(p, mes_inicio=None):
    m = montos(p)
    quien = 'Para alumnos de NUEVO INGRESO' if p['solo_nuevo_ingreso'] else 'Para todos los alumnos'
    texto = (f"{quien}, del {fecha_texto(p['inicio'])} al {fecha_texto(p['fin'])}: {beneficios(p)}. "
             f"Total para empezar (inscripción, primera mensualidad y uniforme): ${m['total']:,} MXN.")
    if p['colegiatura_2x1'] and mes_inicio:
        siguiente = MESES[mes_inicio % 12]
        texto += f' Si empiezas en {MESES[mes_inicio - 1]}, el mes de {siguiente} es gratis.'
    if p['descuento_uniforme']:
        texto += (f" Tienes {ESCUELA['plazo_uniforme_nuevo']} desde la inscripción para comprar el uniforme "
                  'conservando el descuento.')
    if p['solo_nuevo_ingreso']:
        texto += ' No aplica a reingresos.'
    if p['nota']:
        texto += ' ' + p['nota'].strip()
    return texto


def resumen(p):
    """Frase corta para añadir a otras respuestas (costos, inscripción, información)."""
    m = montos(p)
    quien = 'de nuevo ingreso' if p['solo_nuevo_ingreso'] else 'vigente'
    return (f"Con la promoción {quien} (hasta el {fecha_texto(p['fin'])}): {beneficios(p)}. "
            f"Total para empezar: ${m['total']:,} MXN.")
