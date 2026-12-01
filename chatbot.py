r"""Chatbot basado en reglas de MDK Tuchtlán (Proyectos 1 y 2).

Se conserva la lógica original. Cambios para el proyecto final:
- El estado de la conversación se puede exportar/importar como diccionario
  (``exportar_contexto`` / ``desde_contexto``). Así la API Flask no guarda
  nada entre solicitudes: el contexto de cada usuario vive en su sesión de
  Streamlit y se envía con cada mensaje.
- La fecha por omisión es la de la Ciudad de México, no la del servidor.
- NLTK es opcional: si no está instalado se usa una expresión regular
  equivalente a ``RegexpTokenizer(r'\w+')``.
"""
import re
import unicodedata
from datetime import date, datetime
from zoneinfo import ZoneInfo

from . import promociones
from .conocimiento import ESCUELA, CONTACTO, REQUISITOS

try:
    from nltk.tokenize import RegexpTokenizer
    TOKENIZADOR = RegexpTokenizer(r'\w+')
    _tokenizar = TOKENIZADOR.tokenize
except ImportError:  # pragma: no cover - depende del entorno
    def _tokenizar(texto):
        return re.findall(r'\w+', texto)

ZONA = ZoneInfo('America/Mexico_City')


def hoy_mexico():
    return datetime.now(ZONA).date()

# MÓDULO 3 — Preparación del mensaje con NLTK

def normalizar(texto):
    """NLTK separa tokens sin descargar corpus; conserva números y palabras."""
    texto = ''.join(c for c in unicodedata.normalize('NFD', texto.lower())
                    if unicodedata.category(c) != 'Mn')
    return ' '.join(_tokenizar(texto))

# MÓDULO 4 — Reglas de reconocimiento de intenciones
# Se permiten varias intenciones en un mensaje; orden fijo y respuestas sin azar.
PATRONES = {
    'otras_artes': r'\b(karate|judo|box|boxeo|kung fu|kungfu|jiu ?jitsu|jiujitsu|kickboxing|kick boxing|muay thai|mma|aikido|capoeira|kendo|lucha libre)\b',
    'reingreso': r'\b(reingreso|regresar|regreso|regresa|volver|baja|exalumno)\b',
    'promocion': r'\b(promocion|promociones|descuento|gratis|gratuito|gratuita|2x1|octubre|noviembre|diciembre|enero)\b',
    'ubicacion': r'\b(donde|ubicacion|direccion|domicilio)\b|como (?:puedo |podemos )?llegar\b',
    'contacto': r'\b(whatsapp|telefono|contacto|numero|comunicar|humano|persona)\b',
    'horarios': r'\b(horario|horarios|dias|hora|turno|turnos|sabado|sabados|domingo|domingos|viernes)\b',
    'visita': r'\b(?:puedo|podemos|podria|podriamos) (?:ir|asistir|llegar|llevar|visitar)\b|que (?:necesito|debo|tengo que) (?:para )?(?:llevar|asistir|ir)\b|primera clase|primer dia',
    'fin_semana': r'\b(sabado|sabados|domingo|domingos|sabatino|sabatinos|dominical|dominicales)\b|fin(?:es)? de semana|weekend',
    'edades': r'\b(edad|edades|anos|preescolar|preescolares|adultos|adulto|nina|ninas|nino|ninos|juvenil|juveniles|infantil|infantiles)\b',
    'documentos': r'\b(documentos|documentacion|requisitos?|requier\w*|acta|ine|fotografias|papeles)\b|que (?:necesito|necesita|necesitan|piden|se necesita|debo llevar|tengo que llevar) para (?:inscribirme|inscribirse|inscribir|ingresar|entrar)\b',
    'clase_muestra': r'\b(prueba|muestra|probar|cita|reservar|reserva)\b',
    'uniforme': r'\b(uniforme|dobok|ropa|pants|playera|logos|logotipos)\b',
    'proteccion': r'\b(proteccion|protecciones|equipo|amarilla|careta|casco|peto|petos|guantes|codera|coderas|espinillera|espinilleras|concha|bucal|empeineras|mochila)\b',
    'experiencia': r'\b(principiante|principiantes|avanzado|avanzados|experiencia|constancia)\b|otra escuela|nunca he practicado',
    'evaluaciones': r'\b(examen|examenes|kup|reforzamiento|grado|cinta|cuello)\b',
    'mensualidad': r'\b(mensualidad|colegiatura|mensualidades|mes)\b|al mes',
    'inscripcion': r'\b(inscripcion|inscribirme|inscribirse|inscribir|inscribo|ingresar)\b',
    'costos': r'\b(costo|costos|precio|precios|tarifa|tarifas)\b|cuanto (?:cuesta|cuestan|cobran|vale|valen|pago|pagaria|debo|es|son)',
    'descripcion_clases': r'como (?:son|es|funcionan|funciona) (?:las |la |sus |tus )?clases?\b|que (?:hacen|ensenan|aprenden|se aprende|se hace) (?:en |durante )?(?:las |la |sus )?clases?\b|en que consisten (?:las |sus )?clases\b',
    'identidad': r'que es mdk|que es la escuela|asociacion|moo duk',
    'ayuda': r'\b(ayuda|ayudame|menu|opciones)\b',
    'informacion': r'\b(informes|informacion|info|informarme)\b',
}
REGLAS = {k: re.compile(v) for k, v in PATRONES.items()}
OTRAS_ARTES_NOMBRE = {'karate': 'karate', 'judo': 'judo', 'box': 'box', 'boxeo': 'box', 'kung fu': 'kung fu',
                      'kungfu': 'kung fu', 'jiu jitsu': 'jiu-jitsu', 'jiujitsu': 'jiu-jitsu',
                      'kickboxing': 'kickboxing', 'kick boxing': 'kickboxing', 'muay thai': 'muay thai',
                      'mma': 'artes marciales mixtas (MMA)', 'aikido': 'aikido', 'capoeira': 'capoeira',
                      'kendo': 'kendo', 'lucha libre': 'lucha libre'}

# Respuestas controladas sobre artículos oficiales y precios de la escuela.
def articulo_mencionado(t):
    for patron, articulo in [
        (r'\b(uniforme|dobok)\b', 'uniforme'),
        (r'\b(careta|casco)\b', 'careta'),
        (r'\b(petos?|pechera)\b', 'peto'),
        (r'\bguantes?\b', 'guantes'),
        (r'\bcoderas?\b', 'codera'),
        (r'\bespinilleras?\b', 'espinillera'),
        (r'\bconcha\b', 'concha'),
        (r'\b(empeineras?|empeineras?)\b', 'empeineras'),
        (r'\bprotector bucal|\bbucal\b', 'bucal'),
        (r'\bmochilas?\b', 'mochila')]:
        if re.search(patron, t):
            return articulo
    return None

CON_ARTICULO = {'careta': 'la careta (casco de protección)', 'peto': 'el peto', 'guantes': 'los guantes',
                'uniforme': 'el uniforme', 'codera': 'la codera', 'espinillera': 'la espinillera',
                'concha': 'la concha', 'empeineras': 'las empeineras', 'bucal': 'el protector bucal',
                'mochila': 'la mochila'}
INDEFINIDO = {'careta': 'una careta (casco de protección)', 'peto': 'un peto', 'guantes': 'unos guantes',
              'uniforme': 'un uniforme', 'codera': 'una codera', 'espinillera': 'una espinillera',
              'concha': 'una concha', 'empeineras': 'unas empeineras', 'bucal': 'un protector bucal',
              'mochila': 'una mochila'}


def _de(frase):
    """«de» + «el peto» → «del peto»."""
    return 'del ' + frase[3:] if frase.startswith('el ') else 'de ' + frase


# «¿Lo necesita ya?», «¿es obligatorio desde el primer día?», «ahorita que es nuevo…»
PREGUNTA_PLAZO = re.compile(r'\b(necesit\w*|obligatori\w*|requier\w*|ocup\w*|plazo|tiempo|cuando|urge|urgente|'
                            r'nuevo|nueva|nuevos|nuevas|ingreso|empez\w*|empiez\w*|comenz\w*|comienz\w*|inicio|'
                            r'primer\w*|ahorita|todavia|aun)\b|tengo que|debo (?:comprar|tener|llevar)|hace falta')


def respuesta_equipo(pregunta, articulo=None, foto=False):
    t = normalizar(pregunta)
    articulo = articulo or articulo_mencionado(t)
    e = ESCUELA['equipo']
    if articulo == 'casco':
        articulo = 'careta'
    nombres = {'careta':'careta (casco de protección)', 'peto':'peto',
               'guantes':'guantes', 'uniforme':'uniforme', 'codera':'codera',
               'espinillera':'espinillera', 'concha':'concha',
               'empeineras':'empeineras', 'bucal':'protector bucal',
               'mochila':'mochila'}
    nombre = nombres.get(articulo, 'equipo de protección')
    con = CON_ARTICULO.get(articulo, 'el equipo de protección')   # «el peto», «los guantes»
    intro = f'En la foto parece haber {INDEFINIDO.get(articulo, nombre)}. ' if foto else ''
    compra = 'El uniforme y todo el equipo de protección oficial se adquieren exclusivamente en la escuela.'
    consulta_precio = bool(re.search(r'\b(cuanto|costo|costos|precio|precios|vale|cuestan|paquete)\b', t))
    consulta_uso = bool(re.search(r'\b(sirve|servira|funcional|funciona|usar|llevar|aceptan|permiten|mio|este|esta)\b', t))
    if articulo == 'uniforme':
        base = f"El uniforme oficial cuesta ${ESCUELA['costos']['uniforme']:,} MXN e incluye casaca, pantalón y cinta blanca. "
        plazo = (f"Los alumnos de nuevo ingreso tienen {ESCUELA['plazo_uniforme_nuevo']} para adquirirlo; "
                 'mientras tanto pueden asistir con pants y playera.')
        if foto and consulta_uso:
            return intro + ('Para las clases se utiliza el uniforme oficial adquirido en la escuela; uno de otro '
                            'color o con otros logotipos no se permite. ' + plazo)
        if PREGUNTA_PLAZO.search(t) and not consulta_precio:
            return intro + (f"Si es alumno de nuevo ingreso, no necesita el uniforme desde el primer día: tiene "
                            f"{ESCUELA['plazo_uniforme_nuevo']} para adquirirlo y, mientras tanto, puede asistir "
                            'con pants y playera. ' + base + compra)
        return intro + base + compra + ' ' + plazo
    if articulo and (consulta_precio or re.search(r'\btalla|\bmedida|\bdimens|\bcolor',t)):
        precios = {'careta':'$850 MXN; tallas chica, mediana y grande; colores azul o rojo',
                   'peto':'$905 MXN en tallas 00 a 4, o $1,015 MXN en talla 5',
                   'guantes':'$585 MXN por par; tallas chica, mediana y grande',
                   'codera':'$605 MXN por unidad; tallas extrachica, chica, mediana y grande',
                   'espinillera':'$605 MXN por unidad; tallas extrachica, chica, mediana y grande',
                   'concha':'$525 MXN por unidad; modelos para niña o niño y tallas chica, mediana y grande',
                   'empeineras':'$585 MXN por par; tallas chica, mediana y grande',
                   'bucal':'$200 MXN', 'mochila':'$930 MXN'}
        dato = precios.get(articulo, '')
        if re.search(r'\b(talla|medida|dimension)\w*\b',t):
            return intro + f'Las opciones {_de(con)} son: {dato}. No puedo comprobar la talla ni medirlo a partir de la foto; en la escuela pueden ayudarte a elegirlo. ' + compra
        if 'color' in t:
            return intro + (f'La escuela ofrece {con} en estas opciones: {dato}. ' if articulo == 'careta' else f'Para {con}, confirma los colores disponibles en la escuela. ') + 'La foto no basta para determinar si un artículo externo es oficial. ' + compra
        return intro + f'El precio {_de(con)} es {dato}. ' + compra
    if articulo and foto:
        if re.search(r'\b(es|parece|identifica|que es|cual es)\b',t) and not consulta_uso:
            return intro.strip() + ' ' + compra
        if re.search(r'\b(funciona|funcional|estado|roto|seguro)\b',t):
            return intro + 'No puedo comprobar su estado ni su capacidad de protección con una fotografía. ' + compra
        return intro + 'Para entrenar se utiliza el equipo oficial adquirido en la escuela; una foto no permite comprobar su talla ni su estado. ' + compra
    if articulo and articulo != 'mochila' and PREGUNTA_PLAZO.search(t):
        return ('El equipo de protección es obligatorio a partir de cinta amarilla (9.º kup), así que un alumno de '
                'nuevo ingreso (cinta blanca) no lo necesita desde el primer día; puede comprarlo antes o comenzar '
                'con peto y careta. ' + compra)
    if articulo:
        verbo = 'se adquieren' if articulo in ('guantes', 'empeineras') else 'se adquiere'
        return (f'{con[0].upper() + con[1:]} {verbo} directamente en la escuela: el uniforme y todo el '
                'equipo de protección oficial se venden exclusivamente allí.')
    return ('El equipo básico incluye peto, careta (casco), espinilleras, coderas y concha. '
            f'El paquete completo cuesta ${e["paquete"]:,} MXN; con mochila, ${e["paquete_mochila"]:,} MXN. '
            'Es obligatorio tener el equipo básico completo al llegar a cinta amarilla (9.º kup). '
            'Si el alumno aún es cinta blanca, puede comprarlo antes o comenzar con peto y careta. '
            'Guantes, empeineras, bucal y mochila son adicionales. ' + compra)

# MÓDULO 5 — Motor de conversación y respuestas
class ChatbotMDK:
    def __init__(self, fecha=None):
        # Fecha explícita para reproducir las pruebas. La interfaz usa fecha actual de México.
        self.fecha = fecha or hoy_mexico()
        self.historial = []
        self.tipo_alumno = None
        self.mes_consulta = None
        self.cerrado = False

    # ---------------- promociones (se leen de promociones.toml) ----------------
    def _mes_objetivo(self, t):
        """Mes y año sobre los que se pregunta: el mencionado o el actual."""
        mes = self.mes_consulta or self.fecha.month
        anio = self.fecha.year if mes >= self.fecha.month - 1 else self.fecha.year + 1
        anos = re.findall(r'\b(20\d{2})\b', t)
        if anos:
            anio = int(anos[0])
        return anio, mes

    def _promo_actual(self):
        """Promoción vigente hoy que aplica a quien pregunta (o None)."""
        p = promociones.vigente(self.fecha)
        if p and p['solo_nuevo_ingreso'] and self.tipo_alumno == 'reingreso':
            return None
        return p

    def _resumen_promo(self):
        p = self._promo_actual()
        return (' ' + promociones.resumen(p)) if p else ''

    def promocion(self, texto):
        t = normalizar(texto)
        c = ESCUELA['costos']
        anio, mes = self._mes_objetivo(t)
        p = promociones.del_mes(anio, mes)
        nombre_mes = f'{promociones.MESES[mes - 1]} de {anio}'
        actual = promociones.vigente(self.fecha)
        if p is None:
            texto_base = f'No tenemos una promoción registrada para {nombre_mes}.'
            if actual and (anio, mes) != (self.fecha.year, self.fecha.month):
                return texto_base + ' La promoción vigente es esta: ' + promociones.texto_completo(actual, self.fecha.month)
            return texto_base + ' ' + CONTACTO
        if p['fin'] < self.fecha:
            texto_base = f"La promoción «{p['nombre']}» terminó el {promociones.fecha_texto(p['fin'])}."
            if actual:
                return texto_base + ' Ahora está vigente esta: ' + promociones.texto_completo(actual, self.fecha.month)
            return texto_base + ' ' + CONTACTO
        if p['solo_nuevo_ingreso'] and self.tipo_alumno == 'reingreso':
            return (f"La promoción es exclusiva de nuevo ingreso. En reingreso se paga la colegiatura vigente: "
                    f"${c['mensualidad']:,} MXN al mes. ¡Nos dará gusto recibirte de nuevo!")
        prefijo = ''
        if p['inicio'] <= self.fecha and re.search(r'\b(vigente|sigue|siguen|todavia|aun|valida|aplica|activa)\b', t):
            prefijo = f"Sí, está vigente hasta el {promociones.fecha_texto(p['fin'])}. "
        return prefijo + promociones.texto_completo(p, mes)

    # ---------------- información completa por edad ----------------
    def info_completa(self, edad, t):
        c = ESCUELA['costos']
        quien = ('un niño' if re.search(r'\b(hijo|nino|sobrino|nieto)\b', t) else
                 'una niña' if re.search(r'\b(hija|nina|sobrina|nieta)\b', t) else 'alguien')
        if edad < 9:
            grupo = 'Preescolar e Infantil Menor, de lunes a jueves de 5:00 a 6:00 p. m.'
        elif edad == 9:
            grupo = ('a los 9 años lo valoramos según su edad y nivel: puede ser el turno de 5:00 a 6:00 p. m. '
                     'o el de 6:00 a 7:00 p. m., de lunes a jueves.')
        else:
            grupo = 'Infantil Mayor y Juveniles, de lunes a jueves de 6:00 a 7:00 p. m.'
        p = self._promo_actual()
        uniforme = f"${c['uniforme']:,} MXN"
        if p and p['descuento_uniforme']:
            uniforme += f" (${promociones.montos(p)['uniforme']:,} con la promoción)"
        lineas = [
            f'¡Qué gusto! Esta es la información para {quien} de {edad} años:',
            f'• **Grupo:** {grupo}',
            f"• **Costos:** inscripción ${c['inscripcion']:,} y mensualidad ${c['mensualidad']:,} MXN.{self._resumen_promo()}",
            f'• **Requisitos:** {REQUISITOS}',
            f"• **Uniforme:** {uniforme}; tiene {ESCUELA['plazo_uniforme_nuevo']} para comprarlo y, mientras tanto, "
            'puede venir con pants y playera.',
            '• **Clase muestra gratuita** para que nos conozca.',
            f"📍 Estamos en {ESCUELA['direccion']}.",
            f"¿Te gustaría agendar su clase muestra? Escríbenos por WhatsApp al {ESCUELA['whatsapp']}.",
        ]
        return '  \n'.join(lineas)

    def presentacion(self):
        p = self._promo_actual()
        promo = f" Este mes, para nuevo ingreso: {promociones.beneficios(p)}." if p else ''
        c = ESCUELA['costos']
        datos = '  \n'.join([
            f"📍 {ESCUELA['direccion']}.",
            '🕔 Lunes a jueves: 5:00–6:00 p. m. Preescolar e Infantil Menor (3 a 9 años) · '
            '6:00–7:00 p. m. Infantil Mayor y Juveniles.',
            f"💲 Inscripción ${c['inscripcion']:,} y mensualidad ${c['mensualidad']:,} MXN.{promo}",
            '🥋 Puedes venir a una **clase muestra gratuita** con pants y playera.',
        ])
        return ('Somos **MDK Tuchtlán**, escuela de **taekwondo** que forma parte de la **Asociación Mexicana MDK, '
                'A.C.** (sistema Moo Duk Kwan). Formamos niñas, niños y jóvenes con disciplina, respeto y constancia.'
                '\n\n' + datos + '\n\n¿Qué edad tiene quien desea entrenar? Así te recomiendo su grupo.')

    def responder(self, mensaje):
        t = normalizar(mensaje)
        if re.fullmatch(r'\d{1,2}(?: anos)?', t) and self.historial and 'que edad' in normalizar(self.historial[-1]['respuesta']):
            t = re.search(r'\d+', t).group() + ' anos'
        if not t:
            return {'intenciones': ['vacio'], 'respuesta': 'Escribe una pregunta para comenzar.'}
        if self.cerrado:
            return {'intenciones': ['cerrado'], 'respuesta': 'La conversación terminó. Pulsa Nueva conversación para comenzar otra.'}
        if re.fullmatch(r'(salir|adios|hasta luego|terminar|cerrar)', t):
            self.cerrado = True
            return self._guardar(mensaje, ['despedida'], 'Gracias por consultar MDK Tuchtlán. ¡Hasta pronto!')
        if re.search(r'\b(reingreso|regresar|regreso|regresa|volver|baja|exalumno)\b', t):
            self.tipo_alumno = 'reingreso'
        elif re.search(r'nuevo ingreso|primera vez|soy nuevo|es nuevo', t):
            self.tipo_alumno = 'nuevo'
        encontrados = [i + 1 for i, m in enumerate(promociones.MESES) if re.search(r'\b' + m + r'\b', t)]
        if encontrados:
            self.mes_consulta = encontrados[0]
        elif self.mes_consulta is None:
            self.mes_consulta = self.fecha.month
        saluda = bool(re.match(r'(hola|buenas|buenos dias|buenas tardes|buenas noches)\b', t))
        if re.fullmatch(r'(?:(?:ok|okey|vale|perfecto|listo|excelente|muy bien|si)\s+)?(?:muchas\s+)?gracias'
                        r'(?:\s+(?:por todo|por la informacion|por la info|muy amable|igualmente))?', t):
            return self._guardar(mensaje, ['agradecimiento'],
                                 '¡A ti! Si tienes otra duda, aquí estoy. Te esperamos en MDK Tuchtlán.')
        # Beneficios o descuentos retoman la promoción, incluso si se pregunta «¿y los beneficios?».
        # Se resuelve antes de «mes», que de otro modo activaría la mensualidad.
        if re.search(r'\b(beneficio|beneficios|descuento|descuentos)\b', t) and not articulo_mencionado(t):
            return self._guardar(mensaje, ['promocion'], self._con_saludo(self.promocion(t), saluda))
        intenciones = [k for k, r in REGLAS.items() if r.search(t)]
        if re.fullmatch(r'(hola|buenas|buenos dias|buenas tardes|buenas noches)', t):
            intenciones = ['saludo']
        # Evitar respuestas genéricas duplicadas cuando hay temas específicos.
        if 'otras_artes' in intenciones:
            intenciones = [i for i in intenciones if i not in ('horarios', 'descripcion_clases', 'informacion', 'ayuda')]
        if 'fin_semana' in intenciones:
            intenciones = [i for i in intenciones if i not in ('horarios', 'visita')]
        if 'costos' in intenciones and not re.search(r'cuantos anos|desde que edad|a que edad', t):
            intenciones = [i for i in intenciones if i != 'edades']
        if 'visita' in intenciones and not re.search(r'edad|anos|adulto', t):
            intenciones = [i for i in intenciones if i != 'edades']
        if 'ubicacion' in intenciones and re.search(r'como (?:puedo |podemos )?llegar', t):
            intenciones = [i for i in intenciones if i != 'visita']
        if 'clase_muestra' in intenciones and not re.search(r'promocion|descuento|noviembre|diciembre|2x1', t):
            intenciones = [i for i in intenciones if i != 'promocion']
        if 'uniforme' in intenciones or 'evaluaciones' in intenciones or 'mensualidad' in intenciones or 'proteccion' in intenciones:
            intenciones = [i for i in intenciones if i != 'costos']
        if 'documentos' in intenciones and not re.search(r'costo|precio|cuanto|cobran', t):
            intenciones = [i for i in intenciones if i != 'inscripcion']
        if 'costos' in intenciones:                       # «costos» ya incluye inscripción y mensualidad
            intenciones = [i for i in intenciones if i not in ('inscripcion', 'mensualidad')]
        if 'inscripcion' in intenciones:                  # «inscripción» ya incluye los requisitos
            intenciones = [i for i in intenciones if i != 'documentos']
        if 'reingreso' in intenciones and 'promocion' in intenciones:   # la promoción ya explica el reingreso
            intenciones = [i for i in intenciones if i != 'reingreso']
        if 'promocion' in intenciones and 'costos' in intenciones and self._promo_actual():
            intenciones = [i for i in intenciones if i != 'promocion']   # «costos» ya resume la promoción
        if 'promocion' in intenciones:                    # la promoción ya incluye los costos
            intenciones = [i for i in intenciones if i not in ('costos', 'mensualidad')]
        if not intenciones and t in ('y en diciembre', 'y diciembre', 'y en noviembre', 'y noviembre'):
            intenciones = ['promocion']
        # Información completa para una edad concreta («tengo un hijo de 7 años, dame la información»).
        edad_match = re.search(r'\b(\d{1,2}) anos\b', t)
        pide_todo = ('informacion' in intenciones or 'ayuda' in intenciones or
                     re.search(r'\b(completa|todo|toda|detalles)\b', t))
        if edad_match and pide_todo and 3 <= int(edad_match.group(1)) < 18:
            respuesta = self.info_completa(int(edad_match.group(1)), t)
            return self._guardar(mensaje, ['informacion_completa'], self._con_saludo(respuesta, saluda))
        # «Ayuda» e «información» solo se responden si no hay un tema más concreto.
        if len(intenciones) > 1:
            intenciones = [i for i in intenciones if i not in ('ayuda', 'informacion', 'saludo')] or intenciones
        if not intenciones:
            intenciones = ['desconocida']
        # El equipamiento tiene prioridad sobre patrones genéricos de costo o visita.
        if ('proteccion' in intenciones or 'uniforme' in intenciones or
                articulo_mencionado(t) or re.search(r'\b(equipo completo|equipo basico)\b', t)):
            return self._guardar(mensaje, ['equipamiento'], self._con_saludo(respuesta_equipo(mensaje), saluda))
        c = ESCUELA['costos']
        wa = ESCUELA['whatsapp']
        respuestas = {
            'saludo': ('¡Hola! Bienvenido a MDK Tuchtlán, escuela de taekwondo. Puedo informarte sobre horarios, '
                       'costos, promociones, inscripción, ubicación, uniforme y equipo. ¿Qué te gustaría saber?'),
            'informacion': self.presentacion(),
            'otras_artes': '',
            'descripcion_clases': ('Nuestras clases son de taekwondo y recibimos alumnos principiantes y avanzados en '
                                   'grupos preescolares, infantiles y juveniles. Elegimos el grupo según la edad y el '
                                   'nivel, y promovemos la disciplina, el respeto y la constancia. Puedes conocernos con '
                                   'una clase muestra gratuita. ¿Qué edad tiene quien desea asistir?'),
            'identidad': ('Somos MDK Tuchtlán, escuela de taekwondo que forma parte de la Asociación Mexicana MDK, '
                          'A.C. (sistema Moo Duk Kwan). Promovemos la disciplina, el respeto y la constancia.'),
            'horarios': ESCUELA['horarios'],
            'fin_semana': ('Por ahora nuestras clases son de lunes a jueves; no hay clases los sábados ni domingos. '
                           'Horarios: de 5:00 a 6:00 p. m. Preescolar e Infantil Menor, y de 6:00 a 7:00 p. m. '
                           'Infantil Mayor y Juveniles.'),
            'ubicacion': 'Estamos en ' + ESCUELA['direccion'] + '. ¡Te esperamos!',
            'contacto': CONTACTO,
            'edades': ('Recibimos niñas y niños desde los 3 años, en grupos preescolares, infantiles y juveniles. '
                       '¿Qué edad tiene tu hija o hijo? Así te recomiendo su grupo.'),
            'visita': ('Pueden venir a una clase muestra gratuita con pants y playera, de lunes a jueves: de 5:00 a '
                       '6:00 p. m. Preescolar e Infantil Menor, y de 6:00 a 7:00 p. m. Infantil Mayor y Juveniles. '
                       f'Para agendarla, escríbenos por WhatsApp al {wa}.'),
            'documentos': f'Para inscribirte necesitas: {REQUISITOS}',
            'clase_muestra': ('Sí, tenemos una clase muestra gratuita. Puedes venir con pants y playera. Para '
                              f'agendarla, escríbenos por WhatsApp al {wa}.'),
            'uniforme': respuesta_equipo('uniforme', 'uniforme'),
            'proteccion': respuesta_equipo('equipo'),
            'experiencia': ('Recibimos alumnos principiantes y avanzados. Si ya practicaste taekwondo y tienes '
                            'constancia de tu último grado, lo respetamos.'),
            'evaluaciones': ('Costos de evaluación: examen de cambio de grado $750 MXN; cinta Kup $135; cuello Kup '
                             '$90; y examen de reforzamiento para preescolares $300. Para conocer las próximas fechas '
                             f'y lo que corresponde a tu grado, escríbenos por WhatsApp al {wa}.'),
            'mensualidad': (f"La mensualidad es de ${c['mensualidad']:,} MXN. Los exámenes y artículos Kup se pagan "
                            'aparte.' + self._resumen_promo()),
            'inscripcion': (f"La inscripción cuesta ${c['inscripcion']:,} MXN y te ayudamos a elegir el grupo según "
                            f'la edad y el nivel del alumno.{self._resumen_promo()} Necesitarás: {REQUISITOS} '
                            f'Para iniciar tu inscripción, escríbenos por WhatsApp al {wa}.'),
            'costos': (f"Costos regulares: inscripción ${c['inscripcion']:,}, mensualidad ${c['mensualidad']:,} y "
                       f"uniforme ${c['uniforme']:,} MXN." +
                       (self._resumen_promo() or
                        f" En total, ${c['inscripcion'] + c['mensualidad'] + c['uniforme']:,} MXN para empezar.")),
            'ayuda': ('Puedo informarte sobre horarios, edades, ubicación, costos, promociones, requisitos de '
                      'inscripción, clase muestra, uniforme y equipo de protección. También puedes enviarme una '
                      'foto de un artículo (careta, guantes, peto o uniforme). ¿Qué te gustaría saber?'),
            'desconocida': ('¿Tu consulta es sobre horarios, costos, inscripción o clases? Si prefieres atención '
                            f'personal, escríbenos por WhatsApp al {wa}.'),
        }
        if 'otras_artes' in intenciones:
            arte = OTRAS_ARTES_NOMBRE.get(REGLAS['otras_artes'].search(t).group(1), 'esa disciplina')
            respuestas['otras_artes'] = (
                f'En MDK Tuchtlán no impartimos {arte}: somos una escuela de **taekwondo**, del sistema Moo Duk Kwan. '
                'Tenemos clases de lunes a jueves para niñas, niños y jóvenes desde los 3 años. ¿Te gustaría conocer '
                'nuestros horarios o agendar una clase muestra gratuita?')
        if 'edades' in intenciones:
            if re.search(r'\badultos?\b', t):
                respuestas['edades'] = f'Para conocer las opciones para adultos, escríbenos por WhatsApp al {wa}.'
            elif edad_match:
                edad = int(edad_match.group(1))
                if edad < 3:
                    respuestas['edades'] = ('Recibimos niñas y niños desde los 3 años. Si tu pequeño aún no los '
                                            f'cumple, escríbenos por WhatsApp al {wa} para valorar su integración '
                                            'con una clase de prueba.')
                elif edad < 9:
                    respuestas['edades'] = (f'Para {edad} años, el grupo recomendado es Preescolar e Infantil Menor: '
                                            'de lunes a jueves, de 5:00 a 6:00 p. m. Puede venir a una clase muestra '
                                            'gratuita para conocernos.')
                elif edad == 9:
                    respuestas['edades'] = ('A los 9 años valoramos el grupo según su edad y nivel: puede ser el turno '
                                            'de 5:00 a 6:00 p. m. o el de 6:00 a 7:00 p. m., de lunes a jueves. En la '
                                            'clase muestra gratuita te ayudamos a decidir.')
                elif edad < 18:
                    respuestas['edades'] = (f'Para {edad} años, el grupo recomendado es Infantil Mayor y Juveniles: '
                                            'de lunes a jueves, de 6:00 a 7:00 p. m. Puede venir a una clase muestra '
                                            'gratuita para conocernos.')
                else:
                    respuestas['edades'] = f'Para conocer las opciones para adultos, escríbenos por WhatsApp al {wa}.'
        if 'reingreso' in intenciones:
            respuestas['reingreso'] = (f"Si te diste de baja y regresas, pagas la colegiatura vigente: "
                                       f"${c['mensualidad']:,} MXN al mes. La promoción de nuevo ingreso no aplica a "
                                       'reingresos.')
        if 'promocion' in intenciones:
            respuestas['promocion'] = self.promocion(t)
        salida = '\n\n'.join(dict.fromkeys(respuestas[i] for i in intenciones))
        return self._guardar(mensaje, intenciones, self._con_saludo(salida, saluda))

    @staticmethod
    def _con_saludo(respuesta, saluda):
        if saluda and not respuesta.startswith('¡Hola'):
            return '¡Hola! ' + respuesta
        return respuesta

    # ---------------- contexto serializable (proyecto final) ----------------
    def exportar_contexto(self):
        """Estado mínimo para continuar la conversación en la siguiente solicitud."""
        return {
            'tipo_alumno': self.tipo_alumno,
            'mes_consulta': self.mes_consulta,
            'cerrado': self.cerrado,
            'ultima_respuesta': self.historial[-1]['respuesta'] if self.historial else None,
        }

    @classmethod
    def desde_contexto(cls, contexto=None, fecha=None):
        bot = cls(fecha=fecha)
        contexto = contexto or {}
        if contexto.get('tipo_alumno') in ('nuevo', 'reingreso'):
            bot.tipo_alumno = contexto['tipo_alumno']
        mes = contexto.get('mes_consulta')
        if isinstance(mes, int) and 1 <= mes <= 12:
            bot.mes_consulta = mes
        bot.cerrado = bool(contexto.get('cerrado', False))
        ultima = contexto.get('ultima_respuesta')
        if isinstance(ultima, str) and ultima:
            # Solo se necesita para el seguimiento «¿qué edad tiene?» → «7».
            bot.historial.append({'turno': 0, 'entrada': '', 'intenciones': [],
                                  'respuesta': ultima[:2000],
                                  'fecha_consulta': bot.fecha.isoformat()})
        return bot

    def _guardar(self, mensaje, intenciones, respuesta):
        fila = {'turno': len(self.historial)+1, 'entrada': mensaje,
                'intenciones': intenciones, 'respuesta': respuesta,
                'fecha_consulta': self.fecha.isoformat()}
        self.historial.append(fila)
        return fila

