"""Pruebas del archivo de promociones y de las respuestas que dependen de él."""
from datetime import date

import pytest

from mdk import promociones
from mdk.chatbot import ChatbotMDK


def test_el_archivo_real_es_valido():
    promos, error = promociones.cargar()
    assert error is None, error
    assert promos, 'promociones.toml no tiene ninguna promoción'


def test_montos_de_noviembre_y_octubre():
    nov = promociones.vigente(date(2026, 11, 30))
    assert promociones.montos(nov)['total'] == 1650          # 300 + 600 + 750
    octu = promociones.vigente(date(2026, 10, 15))
    assert promociones.montos(octu)['total'] == 1400         # 0 + 600 + 800


@pytest.mark.parametrize('contenido,fragmento', [
    ('[[promocion]]\nnombre = "x"\n', 'le falta el campo'),
    ('esto no es toml = = =', 'error de formato'),
    ('[[promocion]]\nnombre = "x"\ninicio = 2026-12-01\nfin = 2026-11-01\nsolo_nuevo_ingreso = true\n'
     'inscripcion_gratis = false\ncolegiatura_2x1 = false\ndescuento_uniforme = 10\n', 'anterior a'),
    ('[[promocion]]\nnombre = "x"\ninicio = "1 de nov"\nfin = 2026-11-01\nsolo_nuevo_ingreso = true\n'
     'inscripcion_gratis = false\ncolegiatura_2x1 = false\ndescuento_uniforme = 10\n', 'debe escribirse como'),
])
def test_archivo_con_errores_no_rompe_y_explica(tmp_path, contenido, fragmento):
    ruta = tmp_path / 'promociones.toml'
    ruta.write_text(contenido, encoding='utf-8')
    promos, error = promociones.cargar(ruta)
    assert promos == [] and fragmento in error
    promociones.cargar()                                     # restaura el archivo real


def test_promocion_nueva_se_usa_sin_tocar_codigo(tmp_path, monkeypatch):
    ruta = tmp_path / 'promociones.toml'
    ruta.write_text('[[promocion]]\nnombre = "Enero"\ninicio = 2027-01-01\nfin = 2027-01-31\n'
                    'solo_nuevo_ingreso = true\ninscripcion_gratis = true\ncolegiatura_2x1 = false\n'
                    'descuento_uniforme = 0\nnota = "Válida solo para los primeros 10 alumnos."\n', encoding='utf-8')
    monkeypatch.setattr(promociones, 'RUTA', ruta)
    texto = ChatbotMDK(fecha=date(2027, 1, 10)).responder('¿Qué promociones hay?')['respuesta']
    assert 'inscripción gratis' in texto and 'primeros 10 alumnos' in texto and '$1,600' in texto


def test_vigencia_y_promocion_terminada():
    bot = ChatbotMDK(fecha=date(2026, 11, 30))
    assert bot.responder('¿Esta promoción sigue vigente?')['respuesta'].startswith('Sí, está vigente')
    assert 'terminó el 31 de octubre' in bot.responder('¿y en octubre?')['respuesta']
    assert 'No tenemos una promoción registrada para enero de 2027' in bot.responder('¿y en enero?')['respuesta']


def test_reingreso_no_recibe_promocion_ni_duplica():
    r = ChatbotMDK(fecha=date(2026, 11, 30)).responder('Quiero regresar, me di de baja, ¿hay promoción?')
    assert r['respuesta'].count('exclusiva de nuevo ingreso') == 1
