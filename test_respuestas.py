"""Respuestas revisadas con la prueba de usuarios del 30/11/2026."""
from datetime import date

from mdk.chatbot import ChatbotMDK

FECHA = date(2026, 11, 30)


def responder(*mensajes):
    bot = ChatbotMDK(fecha=FECHA)
    return [bot.responder(m) for m in mensajes][-1]


def test_otras_artes_marciales():
    r = responder('Hola. Ahí son clases de karate')
    assert r['respuesta'].startswith('¡Hola! En MDK Tuchtlán no impartimos karate')
    assert 'no impartimos box' in responder('¿Dan clases de boxeo?')['respuesta']


def test_costos_y_requisitos_sin_repetir():
    texto = responder('me das costos y qué se requiere para la inscripción')['respuesta']
    assert 'acta de nacimiento' in texto and '$1,650' in texto
    assert texto.count('$300') == 1


def test_informacion_presenta_la_escuela_y_no_el_menu():
    texto = responder('me regalas información')['respuesta']
    assert 'forma parte de la **Asociación Mexicana MDK, A.C.**' in texto
    assert 'Paso Limón' in texto and '¿Por dónde te gustaría empezar?' not in texto


def test_informacion_completa_por_edad():
    texto = responder('tengo un hijo de 7 años dame la información completa para su edad')['respuesta']
    for dato in ('un niño de 7 años', '5:00 a 6:00', '$1,650', 'acta de nacimiento', 'una semana', 'clase muestra'):
        assert dato in texto
    assert 'Puedo informarte sobre' not in texto


def test_ayuda_no_se_agrega_si_ya_hay_respuesta():
    r = responder('ayúdame, ¿qué días hay clases?')
    assert r['intenciones'] == ['horarios']


def test_tono_sin_muletillas():
    for pregunta in ('¿Cuánto cuesta?', '¿Dónde están?', '¿Qué días hay clases?', 'asdf', '¿Qué documentos necesito?'):
        texto = responder(pregunta)['respuesta']
        assert not texto.startswith(('¡Con gusto', '¡Claro')), pregunta


def test_costos_y_promociones_juntos():
    texto = responder('¿Cuánto cuesta y qué promociones hay?')['respuesta']
    assert 'Costos regulares' in texto and '$1,650' in texto and '2×1' in texto
