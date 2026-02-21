"""
knowledge.py — Structured astrological knowledge base.
Contains ~200 transit interpretations indexed by (transit_planet, aspect, natal_point).
Lookup is O(1) via nested dictionary.
"""

from typing import Any, Dict, List, Optional


# =============================================================================
# Zodiac Rulerships (for ASC ruler calculation)
# =============================================================================
SIGN_RULERS = {
    "Aries": "Mars", "Tauro": "Venus", "Géminis": "Mercury",
    "Cáncer": "Moon", "Leo": "Sun", "Virgo": "Mercury",
    "Libra": "Venus", "Escorpio": "Pluto", "Sagitario": "Jupiter",
    "Capricornio": "Saturn", "Acuario": "Uranus", "Piscis": "Neptune",
}

# =============================================================================
# General transit principles
# =============================================================================
GENERAL_PRINCIPLES = {
    "applying": (
        "Fase aplicativa: el aspecto se está formando. Las semillas se siembran, "
        "la tensión y necesidad de cambio se acumulan. Es el período de mayor "
        "potencia del tránsito."
    ),
    "separating": (
        "Fase separativa: el clímax ya pasó. Período de asimilación, ajuste e "
        "integración de las lecciones aprendidas."
    ),
    "triple_transit": {
        "pass_1": "Primer paso (directo): siembra, choque inicial, problemas salen a la superficie.",
        "pass_2": "Segundo paso (retrógrado): culminación o bloqueo interno, proceso se ralentiza.",
        "pass_3": "Tercer paso (directo): eventos concluyentes, implementación de resolución definitiva.",
    },
    "fast_as_trigger": (
        "Los planetas rápidos (Sol, Luna, Mercurio, Venus) actúan como "
        "'detonadores': cuando contactan un punto natal que simultáneamente "
        "está bajo tránsito lento, detonan el evento significativo prometido "
        "por el tránsito mayor."
    ),
    "jupiter_saturn_simultaneous": (
        "Conflicto entre restricción y expansión. Inquietud extrema, "
        "dificultad para decidir si retroceder o avanzar. Si se manejan "
        "bien: Saturno da disciplina para canalizar el crecimiento jupiteriano."
    ),
    "mars_pluto_tense": (
        "Violento impulso de energía instintiva, agresividad, deseo de poder. "
        "Si se reprimen: graves accidentes, agresiones. Evitar herramientas "
        "cortantes, vecindarios peligrosos, riesgos innecesarios."
    ),
    "midlife_crisis": (
        "Crisis de mediana edad (~40 años): Urano op Urano + Neptuno sq Neptuno "
        "+ Plutón sq Plutón. Expandir identidad para incluir cualidades ignoradas."
    ),
    "resistance_somatization": (
        "Cuando un tránsito fuerte exige transformación y la persona se resiste, "
        "la energía bloqueada implosiona hacia el cuerpo físico, causando crisis "
        "o enfermedades que obligan a detenerse y tomar consciencia."
    ),
}

# =============================================================================
# Aspect qualitative differences
# =============================================================================
ASPECT_QUALITIES = {
    "conjunction": "Nuevo ciclo, unión de principios, opera frecuentemente de forma inconsciente.",
    "sextile": "Equilibrio, oportunidad, requiere iniciativa para aprovechar.",
    "square": "Fuerzas de propósitos cruzados, estrés, crisis, obliga a actuar. Mayor crecimiento potencial.",
    "trine": "Flujo fácil, 'estado del ser', peligro de pasividad y complacencia.",
    "opposition": "Culminación de ciclo, confrontación, proyección en los demás, aprendizaje de consciencia.",
}


def _entry(titulo, significado, areas=None, peligros=None, duracion="", consejo=""):
    """Helper to build a knowledge entry."""
    return {
        "titulo": titulo,
        "significado": significado,
        "areas": areas or [],
        "peligros": peligros or [],
        "duracion": duracion,
        "consejo": consejo,
    }


# =============================================================================
# JUPITER TRANSITS
# =============================================================================
JUPITER_ASPECTS = {
    "conjunction": {
        "Sun": _entry(
            "Júpiter conjunción Sol natal",
            "Nuevo ciclo de 12 años. Ola de optimismo, esperanza, bienestar físico. "
            "Aumento de confianza y energía creativa. Nuevos proyectos, estudios, "
            "conexiones que abren puertas.",
            ["identidad", "creatividad", "vitalidad", "proyectos nuevos"],
            ["exceso de confianza", "extravagancia", "asumir más de lo que puede manejar"],
            "2-3 semanas",
            "Aprovechar la energía expansiva para iniciar proyectos significativos, "
            "pero mantener los pies en la tierra."
        ),
        "Moon": _entry(
            "Júpiter conjunción Luna natal",
            "Seguridad emocional, optimismo, bienestar. Más contacto con sentimientos, "
            "calidez, empatía, protección. El hogar cobra importancia vital.",
            ["emociones", "hogar", "familia", "nutrición"],
            ["autoindulgencia", "actitud exigente", "conflicto entre intimidad y libertad"],
            "2-3 semanas",
            "Nutrir las relaciones emocionales y el espacio íntimo."
        ),
        "Venus": _entry(
            "Júpiter conjunción Venus natal",
            "Uno de los tránsitos más agradables. Amor: suaviza dificultades, "
            "nueva relación amorosa exitosa. Dinero: atrae recursos.",
            ["amor", "dinero", "arte", "belleza", "relaciones"],
            ["derroche", "extravagancia", "indulgencia excesiva"],
            "2-3 semanas",
            "Excelente momento para iniciativas artísticas, sociales o románticas."
        ),
        "Mars": _entry(
            "Júpiter conjunción Marte natal",
            "Gran exuberancia, alta energía física, vigor, autoconfianza. "
            "'Acción afortunada': casi cualquier actividad fluye sin esfuerzo.",
            ["acción", "deportes", "proyectos independientes", "energía física"],
            ["exceso de optimismo", "agotamiento físico", "accidentes por temeridad"],
            "2-3 semanas",
            "Canalizar la energía en proyectos concretos y ambiciosos."
        ),
        "Jupiter": _entry(
            "Retorno Jupiteriano (Júpiter conjunción Júpiter natal)",
            "Ocurre cada 11-12 años. Nuevo ciclo de madurez y comprensión más amplia. "
            "Atrae personas beneficiosas, libertad personal, oportunidades educativas, "
            "viajes, ventajas financieras.",
            ["crecimiento", "filosofía", "educación", "viajes", "expansión"],
            ["codicia", "materialismo", "dar la buena suerte por sentada"],
            "3-4 semanas",
            "Participar activamente y estar dispuesto a dar tanto como se recibe."
        ),
        "Asc": _entry(
            "Júpiter conjunción Ascendente",
            "Nuevo ciclo de 12 años de crecimiento personal. Optimismo, proyección "
            "cálida y positiva, atrae personas beneficiosas.",
            ["imagen personal", "salud", "proyección social"],
            ["arrogancia", "tendencia a ganar peso"],
            "2-3 semanas",
            "Proyectar confianza genuina y abrirse a nuevas oportunidades."
        ),
        "MC": _entry(
            "Júpiter conjunción Medio Cielo",
            "Culminación profesional: progreso, expansión de negocio, reconocimiento, "
            "probable ascenso. Esfera de actividades se amplía.",
            ["carrera", "reputación", "logros profesionales", "negocios"],
            ["sobreexpansión", "arrogancia profesional"],
            "2-3 semanas",
            "Momento óptimo para movimientos profesionales audaces pero medidos."
        ),
        "TrueNode": _entry(
            "Júpiter conjunción Nodo Norte natal",
            "Posición altamente afortunada. Karma positivo: recompensas por buenas "
            "acciones pasadas, protección, ganancias inesperadas, herencias, "
            "ayuda de mejores mentores.",
            ["destino", "karma positivo", "oportunidades", "mentores"],
            ["codicia", "materialismo", "dar la buena suerte por sentada"],
            "2-3 semanas",
            "Activar la fe y visión optimista del futuro. Abrirse a recibir."
        ),
    },
    "opposition": {
        "Sun": _entry(
            "Júpiter oposición Sol natal",
            "Culminación de ciclo de 6 años. Evaluación de metas y logros. "
            "Tendencia a exagerar o sobreestimar capacidades.",
            ["identidad", "metas", "proyectos"],
            ["arrogancia", "conflictos con autoridad", "promesas excesivas"],
            "2-3 semanas",
            "Evaluar objetivamente qué funciona y qué necesita ajuste."
        ),
    },
    "square": {
        "Sun": _entry(
            "Júpiter cuadratura Sol natal",
            "Tensión entre deseo de expansión y limitaciones reales. Inquietud, "
            "necesidad de hacer más. Riesgo de comprometerse en exceso.",
            ["crecimiento", "conflictos internos", "decisiones"],
            ["sobrecompromiso", "imprudencia financiera", "arrogancia"],
            "2-3 semanas",
            "Canalizar la inquietud en acciones concretas y realistas."
        ),
    },
    "trine": {
        "Sun": _entry(
            "Júpiter trígono Sol natal",
            "Flujo natural de oportunidades y bienestar. Confianza tranquila, "
            "facilidad para avanzar en proyectos. Buena salud y vitalidad.",
            ["bienestar", "oportunidades", "crecimiento fácil"],
            ["complacencia", "no aprovechar las oportunidades"],
            "2-3 semanas",
            "Aprovechar activamente el flujo positivo; no darlo por sentado."
        ),
    },
    "sextile": {
        "Sun": _entry(
            "Júpiter sextil Sol natal",
            "Oportunidades que requieren iniciativa para materializarse. "
            "Buen momento para contactos sociales y nuevas conexiones.",
            ["oportunidades", "conexiones sociales", "aprendizaje"],
            ["perder oportunidades por pasividad"],
            "1-2 semanas",
            "Tomar la iniciativa; las puertas están entreabiertas."
        ),
    },
}


# =============================================================================
# SATURN TRANSITS
# =============================================================================
SATURN_ASPECTS = {
    "conjunction": {
        "Sun": _entry(
            "Saturno conjunción Sol natal",
            "Enorme responsabilidad, cosecha de ciclo de 14 años. Proyectos sólidos "
            "alcanzan clímax exitoso; los mal planteados colapsan. Restricción de "
            "energía vital, soledad, aislamiento.",
            ["responsabilidad", "estructura", "carrera", "salud"],
            ["depresión", "aislamiento", "agotamiento", "rigidez"],
            "4-6 meses (contacto exacto ~2 semanas)",
            "No iniciar proyectos nuevos. Concentrarse en resolver asuntos pendientes."
        ),
        "Moon": _entry(
            "Saturno conjunción Luna natal",
            "Soledad, aislamiento, depresión, pesimismo. 'Crisis de alienación'. "
            "Sentimientos de culpa, autocrítica excesiva. Responsabilidades externas "
            "conflictan con vida doméstica.",
            ["emociones", "hogar", "familia", "salud mental"],
            ["depresión severa", "aislamiento", "problemas con figura materna"],
            "4-6 meses",
            "Buscar apoyo profesional si la depresión es intensa. Ser paciente."
        ),
        "Saturn": _entry(
            "Retorno de Saturno (Saturno conjunción Saturno natal)",
            "Primer retorno (~28-30 años): fin de juventud, inicio de actividad y "
            "responsabilidad adulta. Libera condicionamientos paternos. "
            "Segundo retorno (~57-60): culminación, cosecha de 30 años.",
            ["madurez", "responsabilidad", "estructura vital", "vocación"],
            ["rigidez", "miedo al cambio", "exceso de carga"],
            "6-12 meses",
            "Aceptar la transición con madurez. Actitud seria hacia trabajo y metas."
        ),
        "Asc": _entry(
            "Saturno conjunción Ascendente natal",
            "Fin de etapa, inicio de período de 5-8 años de preparación. "
            "Responsabilidades aumentan. Cambios físicos: pérdida de peso, "
            "energía baja, imagen más seria.",
            ["imagen personal", "salud", "responsabilidad", "estructura"],
            ["depresión", "pérdida de energía", "aislamiento social"],
            "4-6 meses",
            "Oportunidad para construir nuevo cuerpo y estructura de personalidad."
        ),
        "MC": _entry(
            "Saturno conjunción Medio Cielo",
            "Pináculo donde las preparaciones pasadas tienen consecuencias significativas. "
            "Si se preparó bien: cosecha, logro, poder, liderazgo. "
            "Si se tomaron atajos: crisis, pérdida, derrota profesional.",
            ["carrera", "reputación", "logros", "responsabilidad pública"],
            ["crisis profesional si hubo deshonestidad", "exceso de carga"],
            "4-6 meses",
            "La ética de los años anteriores determina el resultado."
        ),
        "IC": _entry(
            "Saturno conjunción IC (oposición MC)",
            "Final de período bajo, inicio de nueva fase y ascenso gradual. "
            "Vida hogareña como área de inmensa responsabilidad.",
            ["hogar", "familia", "raíces", "vida interior"],
            ["descuidar vida personal por avance profesional"],
            "4-6 meses",
            "Realizar cambios para estabilizar la base íntima."
        ),
    },
    "square": {
        "Sun": _entry(
            "Saturno cuadratura Sol natal",
            "Período crítico de pruebas. Vitalidad baja, bloqueos por circunstancias "
            "o figuras de autoridad.",
            ["vitalidad", "autoridad", "estructura", "pruebas"],
            ["fatiga crónica", "bloqueos", "frustración"],
            "3-4 meses",
            "Ser objetivo y 'cortar por lo sano': evaluar qué funciona y abandonar lo inviable."
        ),
        "Asc": _entry(
            "Saturno cuadratura Ascendente natal",
            "Pruebas severas en relaciones. Tendencia a construir muros. "
            "Soledad, aislamiento, falta de apoyo.",
            ["relaciones", "imagen personal", "aislamiento"],
            ["soledad extrema", "relaciones rotas"],
            "3-4 meses",
            "Amistades sin propósito válido se rompen; las verdaderas se fortalecen."
        ),
    },
    "opposition": {
        "Sun": _entry(
            "Saturno oposición Sol natal",
            "Confrontación con limitaciones externas. Lo que se construyó en la "
            "conjunción se pone a prueba frente a la realidad.",
            ["identidad", "autoridad", "relaciones de poder"],
            ["conflictos con autoridades", "frustración por falta de reconocimiento"],
            "3-4 meses",
            "Mantener la disciplina y aceptar las pruebas como oportunidades de crecimiento."
        ),
    },
    "trine": {
        "Sun": _entry(
            "Saturno trígono Sol natal",
            "Flujo estable y constructivo. Buen sentido del tiempo, construye "
            "estructuras duraderas. Disciplina natural.",
            ["estructura", "disciplina", "logros estables"],
            ["exceso de conservadurismo"],
            "3-4 meses",
            "Aprovechar para construir bases sólidas a largo plazo."
        ),
    },
    "sextile": {
        "Sun": _entry(
            "Saturno sextil Sol natal",
            "Oportunidad para organizar la vida con mayor eficiencia. "
            "La disciplina se aplica con facilidad.",
            ["organización", "disciplina", "progreso gradual"],
            [],
            "2-3 meses",
            "Implementar sistemas y hábitos duraderos."
        ),
    },
}


# =============================================================================
# URANUS TRANSITS
# =============================================================================
URANUS_ASPECTS = {
    "conjunction": {
        "Sun": _entry(
            "Urano conjunción Sol natal",
            "Período más revolucionario: deseo de liberarse de restricciones, "
            "nuevos medios de autoexpresión. Cambios repentinos: rebelión contra "
            "status quo, rupturas con figuras de autoridad, alteraciones drásticas.",
            ["liberación", "individualidad", "cambios radicales", "tecnología"],
            ["rebelión destructiva", "inestabilidad", "rupturas prematuras"],
            "1-2 años (contacto exacto ~2 semanas)",
            "Abrazar el cambio auténtico pero evitar destruir lo valioso por rebeldía."
        ),
        "Moon": _entry(
            "Urano conjunción Luna natal",
            "Despertador que altera mundo íntimo y doméstico. Inquietud, cambios "
            "de humor rápidos, impulsividad. Mudanzas repentinas. Rompe patrones "
            "emocionales infantiles.",
            ["emociones", "hogar", "rutinas", "relaciones íntimas"],
            ["impulsividad emocional", "rupturas familiares", "inestabilidad"],
            "1-2 años",
            "Estar abierto a nuevas formas de vivir la intimidad y el hogar."
        ),
        "Venus": _entry(
            "Urano conjunción Venus natal",
            "Necesidad de liberación en relaciones. Atracciones repentinas hacia "
            "personas muy distintas, romances electrizantes pero inestables.",
            ["relaciones", "amor", "valores", "estética"],
            ["rupturas de relaciones estables", "romances efímeros", "inestabilidad financiera"],
            "1-2 años",
            "Si la relación es sofocante, la frustración saldrá. Buscar libertad con responsabilidad."
        ),
        "Mars": _entry(
            "Urano conjunción Marte natal",
            "Energías altamente explosivas y disruptivas. Impaciencia extrema, "
            "deseo de romper restricciones. Impulsos repentinos de autonomía absoluta.",
            ["acción", "independencia", "energía extrema"],
            ["accidentes severos", "precipitación", "agresividad impulsiva"],
            "1-2 años",
            "PRECAUCIÓN: evitar maquinaria peligrosa, armas, explosivos. Canalizar energía conscientemente."
        ),
        "Jupiter": _entry(
            "Urano conjunción Júpiter natal",
            "Nueva inquietud, deseo de libertad. Cambio de fortuna repentino, "
            "generalmente positivo. Ingresos inesperados, ascensos sorpresivos.",
            ["fortuna", "filosofía", "libertad", "cambios repentinos positivos"],
            ["inestabilidad por exceso de cambios"],
            "1-2 años",
            "Estar abierto a filosofías revolucionarias y oportunidades inusuales."
        ),
        "Asc": _entry(
            "Urano conjunción Ascendente natal",
            "Altera radicalmente forma de ver la vida. Partes reprimidas irrumpen. "
            "Transformaciones físicas notorias. Relaciones asfixiantes en riesgo.",
            ["identidad", "imagen", "liberación personal"],
            ["rebelión descontrolada", "rupturas de relaciones"],
            "1-2 años",
            "Permitir que la nueva identidad emerja sin destruir todo lo anterior."
        ),
        "MC": _entry(
            "Urano conjunción Medio Cielo",
            "Desafía reputación y status. Oportunidades repentinas: promoción "
            "sorpresiva, cambio total de profesión. Si trabajo es opresivo: "
            "rebelión, renuncia abrupta.",
            ["carrera", "vocación", "status", "cambio profesional"],
            ["despido forzado", "inestabilidad profesional"],
            "1-2 años",
            "Abrirse a profesiones innovadoras (tecnología, ciencia, astrología)."
        ),
    },
    "square": {
        "Sun": _entry(
            "Urano cuadratura Sol natal",
            "Tensión entre deseo de libertad y necesidad de estabilidad. "
            "Eventos inesperados que fuerzan cambios.",
            ["identidad", "libertad", "cambios forzados"],
            ["decisiones impulsivas", "rupturas innecesarias"],
            "1-2 años",
            "Buscar el cambio necesario sin destruir todo lo valioso."
        ),
        "Venus": _entry(
            "Urano cuadratura Venus natal",
            "Rupturas si la relación es aburrida o sofocante. Atracciones "
            "repentinas. Necesidad de experimentación y libertad.",
            ["relaciones", "amor", "valores"],
            ["rupturas impulsivas", "romances inestables"],
            "1-2 años",
            "Evaluar qué relaciones necesitan renovación vs. destrucción."
        ),
    },
    "opposition": {
        "Sun": _entry(
            "Urano oposición Sol natal",
            "Crisis de mediana edad (si por edad). Confrontación con lo que se "
            "ha reprimido. Deseo intenso de libertad y autenticidad.",
            ["identidad", "libertad", "autenticidad", "crisis"],
            ["decisiones drásticas e irreversibles"],
            "1-2 años",
            "Integrar las partes negadas de la personalidad con sabiduría."
        ),
    },
}


# =============================================================================
# NEPTUNE TRANSITS
# =============================================================================
NEPTUNE_ASPECTS = {
    "conjunction": {
        "Sun": _entry(
            "Neptuno conjunción Sol natal",
            "Confusiones: desorientación, dudas, parálisis de voluntad, fatiga. "
            "Revelaciones: aumento de sensibilidad, amor, empatía. Preocupación "
            "por significado último de la vida.",
            ["espiritualidad", "creatividad", "identidad", "confusión"],
            ["drogas/alcohol", "'inflación espiritual' mesiánica", "autoengaño"],
            "3-5 años",
            "Buscar expresión artística o espiritual genuina. Evitar escapes."
        ),
        "Venus": _entry(
            "Neptuno conjunción Venus natal",
            "Idealización: enamoramiento de una fantasía, proyección de cualidades "
            "divinas en pareja, ignorando defectos. Dinámica víctima/salvador.",
            ["amor idealizado", "arte", "espiritualidad", "fantasía"],
            ["desilusión dolorosa", "amores imposibles", "engaños", "romances secretos"],
            "3-5 años",
            "Mantener los pies en la tierra en relaciones. No ignorar señales de alerta."
        ),
        "Jupiter": _entry(
            "Neptuno conjunción Júpiter natal",
            "Activación profunda del anhelo de creer en algo supremo. Época más "
            "idealista, deseo de ayudar compasivamente.",
            ["fe", "espiritualidad", "compasión", "idealismo"],
            ["fanatismo", "sectas", "gurús falsos", "riesgos financieros por fe ingenua"],
            "3-5 años",
            "Canalizar el idealismo en acción compasiva concreta."
        ),
        "Moon": _entry(
            "Neptuno conjunción Luna natal",
            "Disolución de fronteras emocionales. Hipersensibilidad, empatía extrema. "
            "Confusión entre sentimientos propios y ajenos.",
            ["emociones", "intuición", "sensibilidad", "hogar"],
            ["confusión emocional", "codependencia", "evasión"],
            "3-5 años",
            "Establecer límites emocionales saludables. Practicar discernimiento."
        ),
    },
    "square": {
        "Sun": _entry(
            "Neptuno cuadratura Sol natal",
            "Tensión entre realidad y fantasía. Confusión sobre dirección de vida. "
            "Vulnerabilidad a engaños.",
            ["identidad", "confusión", "espiritualidad"],
            ["autoengaño", "evasión", "pérdida de dirección"],
            "3-5 años",
            "Buscar claridad a través de prácticas contemplativas honestas."
        ),
    },
    "opposition": {
        "Sun": _entry(
            "Neptuno oposición Sol natal",
            "Los demás proyectan cualidades neptúnicas. Riesgo de ser engañado "
            "por otros. Necesidad de discernimiento agudo.",
            ["relaciones", "proyección", "engaños", "espiritualidad"],
            ["estafas", "relaciones fraudulentas", "pérdida de identidad"],
            "3-5 años",
            "Verificar todo dos veces. No confiar ciegamente."
        ),
    },
}


# =============================================================================
# PLUTO TRANSITS
# =============================================================================
PLUTO_ASPECTS = {
    "conjunction": {
        "Sun": _entry(
            "Plutón conjunción Sol natal",
            "Altera radicalmente el sentido de identidad, forzando 'muerte' de "
            "aspectos falsos u obsoletos. Confrontación de complejos inconscientes, "
            "miedos y partes ocultas.",
            ["identidad", "poder", "transformación", "psicología profunda"],
            ["luchas de poder", "obsesiones", "ambición desproporcionada"],
            "2-3 años",
            "Cooperar con la transformación. Lo que muere necesitaba morir."
        ),
        "Moon": _entry(
            "Plutón conjunción Luna natal",
            "Desentierra recuerdos, traumas infantiles y complejos reprimidos. "
            "Emociones vividas de forma cruda, compulsiva y urgente.",
            ["emociones", "madre", "infancia", "trauma", "poder emocional"],
            ["manipulación", "posesividad", "miedo al abandono", "celos compulsivos"],
            "2-3 años",
            "Terapia profunda recomendada. Purgar viejas dependencias."
        ),
        "Venus": _entry(
            "Plutón conjunción Venus natal",
            "Transformación profunda en vínculos. Insatisfacciones intolerables: "
            "muerte de la antigua forma de la relación para renacer más auténtica.",
            ["relaciones", "sexualidad", "valores", "poder en pareja"],
            ["obsesión", "posesividad extrema", "celos", "manipulación"],
            "2-3 años",
            "Aceptar la transformación de vínculos. Lo compulsivo indica material inconsciente."
        ),
        "Mars": _entry(
            "Plutón conjunción Marte natal",
            "Período de lucha severa, ambición al punto de la crueldad. "
            "Rabia infantil y compulsiones instintivas profundas emergen.",
            ["poder", "agresión", "ambición", "supervivencia"],
            ["violencia", "accidentes", "agresiones físicas", "enemigos"],
            "2-3 años",
            "Manejar trabajando tenazmente por un bien mayor. No reprimir la rabia."
        ),
        "Jupiter": _entry(
            "Plutón conjunción Júpiter natal",
            "Filosofía de vida se transforma mediante 'muerte' ideológica seguida "
            "de renacimiento espiritual.",
            ["filosofía", "religión", "transformación ideológica"],
            ["fanatismo", "obsesión ideológica", "fundamentalismo"],
            "2-3 años",
            "Permitir que las creencias mueran y renazcan. Evitar el dogmatismo."
        ),
        "Asc": _entry(
            "Plutón conjunción Ascendente natal",
            "Crisis extrema de 'muerte y renacimiento' de la personalidad. "
            "Salen a la luz: rabia, celos, sexualidad profunda, necesidad de poder.",
            ["identidad", "poder personal", "transformación radical"],
            ["crisis de identidad extrema", "control obsesivo"],
            "2-3 años",
            "Desintegrar patrones rígidos. Descubrir talentos no explotados."
        ),
        "MC": _entry(
            "Plutón conjunción Medio Cielo",
            "Transformación vocacional obligatoria (dura hasta 2 años). "
            "Escrutinio sobre dirección general de vida y verdadera vocación.",
            ["vocación", "carrera", "poder público", "transformación profesional"],
            ["ser empujado fuera de posición actual", "crisis vocacional"],
            "1-2 años",
            "Si es la vocación real: impulso masivo. Si no: el universo empuja hacia otra dirección."
        ),
    },
    "square": {
        "Sun": _entry(
            "Plutón cuadratura Sol natal",
            "Fuerzas subterráneas desafían la identidad. Luchas de poder intensas. "
            "Resistencia al cambio genera mayor dolor.",
            ["poder", "identidad", "control", "transformación forzada"],
            ["luchas de poder destructivas", "obsesiones", "control"],
            "2-3 años",
            "Soltar el control donde sea necesario. Lo que se resiste, persiste."
        ),
        "Mars": _entry(
            "Plutón cuadratura Marte natal",
            "Impulso violento de energía instintiva. Severas luchas de poder. "
            "Si se frustran: accidentes graves, agresiones.",
            ["poder", "agresión", "energía extrema"],
            ["lesiones violentas", "asaltos", "herramientas peligrosas"],
            "2-3 años",
            "Evitar riesgos físicos. Canalizar la energía en trabajo intenso."
        ),
    },
    "opposition": {
        "Sun": _entry(
            "Plutón oposición Sol natal",
            "Confrontación con el poder de los demás. Luchas de poder en relaciones. "
            "Lo que se proyecta en otros refleja material inconsciente propio.",
            ["relaciones de poder", "sombra", "proyección"],
            ["enemigos poderosos", "manipulación", "conflictos severos"],
            "2-3 años",
            "Reconocer el poder propio sin necesidad de controlar a otros."
        ),
    },
    "trine": {
        "Sun": _entry(
            "Plutón trígono Sol natal",
            "Conocimiento interno de por qué el cambio es necesario. Cooperación "
            "con la transformación, menos resistencia y dolor.",
            ["transformación fluida", "poder personal", "regeneración"],
            [],
            "2-3 años",
            "Fluir con la transformación. El poder personal crece orgánicamente."
        ),
    },
    "sextile": {
        "Sun": _entry(
            "Plutón sextil Sol natal",
            "Oportunidades de transformación que requieren participación activa. "
            "Cambios profundos pero accesibles.",
            ["transformación", "oportunidades de poder"],
            [],
            "2-3 años",
            "Tomar la iniciativa en procesos de transformación personal."
        ),
    },
}


# =============================================================================
# MARS TRANSITS
# =============================================================================
MARS_ASPECTS = {
    "opposition": {
        "Sun": _entry(
            "Marte oposición Sol natal",
            "Culminaciones críticas. Energía física enorme del ego. Si se canaliza: "
            "gran asertividad. Si opera inconscientemente: agresividad ciega.",
            ["ego", "conflictos", "energía", "asertividad"],
            ["temperamento explosivo", "agresividad ciega"],
            "3-7 días",
            "Lo que enfurece revela con qué hay identificación inconsciente."
        ),
    },
    "conjunction": {
        "Moon": _entry(
            "Marte conjunción Luna natal",
            "Extrema irritabilidad, mal humor, impulsividad. Tendencia a 'estallar' "
            "ante incidentes triviales.",
            ["emociones", "hogar", "reactividad"],
            ["explosiones emocionales", "disputas domésticas"],
            "2-4 días",
            "La ira presente se debe a energías pasadas reprimidas. No reaccionar."
        ),
        "Venus": _entry(
            "Marte conjunción Venus natal",
            "Vigoroso deseo sexual, fuerte pasión física. Excelente para "
            "actividades artísticas de alta energía.",
            ["sexualidad", "pasión", "arte", "relaciones"],
            ["lujuria sin ternura si en aspecto tenso"],
            "2-4 días",
            "Canalizar la energía pasional en creatividad y conexión genuina."
        ),
        "Asc": _entry(
            "Marte conjunción Ascendente natal",
            "Asertividad exacerbada, necesidad de demostrar fuerza. "
            "Muchos roces por actuar a la defensiva.",
            ["imagen", "asertividad", "conflictos"],
            ["agresividad", "conflictos innecesarios"],
            "2-4 días",
            "Canalizar la energía en acción constructiva, no en confrontación."
        ),
        "MC": _entry(
            "Marte conjunción Medio Cielo",
            "Estimula impulsos del ego y deseo de trabajo. Excelente para "
            "labores independientes.",
            ["carrera", "ambición", "acción profesional"],
            ["conflictos si otros se atribuyen méritos"],
            "2-4 días",
            "Trabajar con determinación en proyectos propios."
        ),
        "TrueNode": _entry(
            "Marte conjunción Nodo Sur natal",
            "Trae karma de vidas pasadas de agresividad. La energía marciana "
            "debe manejarse con precaución.",
            ["karma", "agresividad pasada", "lecciones"],
            ["accidentes", "cirugías", "hostilidad interna"],
            "2-4 días",
            "Evitar exceso de velocidad, alcohol al conducir, riesgos innecesarios."
        ),
    },
    "square": {
        "Moon": _entry(
            "Marte cuadratura Luna natal",
            "Irritabilidad extrema, 'la gota que colma el vaso'. Discusiones "
            "probables, especialmente en el hogar.",
            ["emociones", "hogar", "conflictos domésticos"],
            ["explosiones", "violencia verbal"],
            "2-4 días",
            "Reconocer que la ira real viene de asuntos más profundos."
        ),
        "Venus": _entry(
            "Marte cuadratura Venus natal",
            "Se rompe el equilibrio en relaciones. Sensación de dar más de lo "
            "que se recibe. Sexualidad vigorosa pero sin ternura.",
            ["relaciones", "sexualidad", "desequilibrio"],
            ["discordia", "egoísmo relacional"],
            "2-4 días",
            "Buscar equilibrio entre dar y recibir."
        ),
        "Asc": _entry(
            "Marte cuadratura Ascendente natal",
            "Período tormentoso en asociaciones. Identificación inflexible "
            "con punto de vista propio.",
            ["relaciones", "conflictos", "inflexibilidad"],
            ["rupturas por terquedad"],
            "2-4 días",
            "Practicar flexibilidad y escucha activa."
        ),
    },
    "trine": {
        "Venus": _entry(
            "Marte trígono Venus natal",
            "Equilibrio perfecto entre ser uno mismo y relacionarse. "
            "Relaciones sexuales satisfactorias.",
            ["relaciones", "sexualidad", "armonía"],
            [],
            "2-4 días",
            "Disfrutar la armonía. Dar y recibir con amabilidad."
        ),
        "MC": _entry(
            "Marte trígono Medio Cielo",
            "Inmensa seguridad y energía física. Actuar de forma decisiva. "
            "Confianza que atrae a otros.",
            ["carrera", "liderazgo", "acción"],
            [],
            "2-4 días",
            "Tomar decisiones profesionales con confianza."
        ),
    },
}


# =============================================================================
# SATURN TRANSIT THROUGH HOUSES
# =============================================================================
SATURN_HOUSES = {
    1: _entry("Saturno en Casa 1", "Redefinición de identidad. Crisis de introspección. Energía baja. Nueva disciplina de salud necesaria.", ["identidad", "salud", "imagen"], ["depresión", "pérdida de peso"], "2.5 años"),
    2: _entry("Saturno en Casa 2", "Presión para estructurar economía y valores. Ansiedad financiera. Forjar independencia verdadera.", ["dinero", "valores", "seguridad"], ["ansiedad financiera", "carencia"], "2.5 años"),
    3: _entry("Saturno en Casa 3", "Pesadez intelectual, excelente para investigación. Pensamiento negativo. Dificultades con hermanos/vecinos.", ["comunicación", "hermanos", "estudio"], ["negatividad mental", "aislamiento comunicativo"], "2.5 años"),
    4: _entry("Saturno en Casa 4", "Fin de ciclo y cimientos para próximos 14 años. Responsabilidades familiares crecen. Introspección radical.", ["hogar", "familia", "raíces", "psicoterapia"], ["carga familiar", "depresión"], "2.5 años"),
    5: _entry("Saturno en Casa 5", "Romance y diversiones dejan de ser frívolos. Sensación de no ser amado. Hobby se vuelve negocio.", ["creatividad", "romance", "hijos"], ["frialdad emocional", "bloqueo creativo"], "2.5 años"),
    6: _entry("Saturno en Casa 6", "Organización forzada en hábitos y empleo. Cargas laborales extenuantes. Purificar cuerpo.", ["trabajo", "salud", "rutinas"], ["agotamiento laboral", "problemas de salud"], "2.5 años"),
    7: _entry("Saturno en Casa 7", "Exámenes definitivos a asociaciones y matrimonios. Relaciones defectuosas se rompen, fuertes maduran.", ["relaciones", "matrimonio", "asociaciones"], ["separaciones", "soledad"], "2.5 años"),
    8: _entry("Saturno en Casa 8", "Restricción en recursos compartidos. Apoyos se cortan. Independencia cruda. Sufrimiento transformador.", ["finanzas compartidas", "sexualidad", "muerte/transformación"], ["corte de apoyos", "crisis financiera"], "2.5 años"),
    9: _entry("Saturno en Casa 9", "Consolidación mental, ética y religiosa. Madurez y pragmatismo. Finalización de estudios rigurosos.", ["filosofía", "educación", "viajes", "ética"], ["rigidez ideológica"], "2.5 años"),
    10: _entry("Saturno en Casa 10", "Cosecha o desastre según la ética anterior. Cúspide de logro si se fue ético.", ["carrera", "logros", "reputación"], ["crisis profesional si hubo deshonestidad"], "2.5 años"),
    11: _entry("Saturno en Casa 11", "Obligaciones con la sociedad. Comprobar si los ideales valieron. Amistades superficiales desaparecen.", ["amigos", "grupos", "ideales"], ["pérdida de amistades", "soledad social"], "2.5 años"),
    12: _entry("Saturno en Casa 12", "Fin del ciclo de 29 años. Cerrar capítulos. Confusión, soledad interior, limpieza kármica.", ["espiritualidad", "karma", "inconsciente"], ["confusión", "soledad extrema", "depresión"], "2.5 años"),
}

# =============================================================================
# JUPITER TRANSIT THROUGH HOUSES
# =============================================================================
JUPITER_HOUSES = {
    1: _entry("Júpiter en Casa 1", "Nuevo ciclo de 12 años. Seguridad en sí mismo, proyección positiva, descubrimiento de capacidades.", ["identidad", "confianza", "imagen"], ["arrogancia", "aumento de peso"], "~1 año"),
    2: _entry("Júpiter en Casa 2", "Expansión económica. Favorable para inversiones.", ["dinero", "valores", "inversiones"], ["despilfarro"], "~1 año"),
    3: _entry("Júpiter en Casa 3", "Expansión a través del entorno. Facilita viajes cortos, comunicación, relaciones con hermanos.", ["comunicación", "hermanos", "viajes cortos"], [], "~1 año"),
    4: _entry("Júpiter en Casa 4", "Seguridad emocional y doméstica profunda. Excelente para bienes raíces.", ["hogar", "familia", "bienes raíces"], [], "~1 año"),
    5: _entry("Júpiter en Casa 5", "Aumenta potencial creativo, diversiones y romance. Más auténtico.", ["creatividad", "romance", "hijos", "diversión"], ["exceso de diversión"], "~1 año"),
    6: _entry("Júpiter en Casa 6", "Plenitud a través del trabajo. Mejor empleo. Excelente vitalidad.", ["trabajo", "salud", "rutinas"], ["aumento de peso"], "~1 año"),
    7: _entry("Júpiter en Casa 7", "Relaciones íntimas excelentes. Mejor tránsito para asociaciones y matrimonio.", ["relaciones", "matrimonio", "asociaciones"], [], "~1 año"),
    8: _entry("Júpiter en Casa 8", "Beneficio por dinero ajeno. Excelente para préstamos y fusión de recursos.", ["finanzas compartidas", "herencias", "transformación"], [], "~1 año"),
    9: _entry("Júpiter en Casa 9", "Ensanchamiento de perspectiva. Viajes largos, estudios, éxito en publicaciones.", ["filosofía", "viajes", "educación", "publicaciones"], [], "~1 año"),
    10: _entry("Júpiter en Casa 10", "Punto más expansivo para carrera y reconocimiento público. Ascensos.", ["carrera", "éxito", "reconocimiento", "ascensos"], ["sobreexpansión", "arrogancia"], "~1 año"),
    11: _entry("Júpiter en Casa 11", "Humanitarismo. Amigos y grupos con objetivos de mejora social.", ["amigos", "grupos", "ideales", "humanitarismo"], [], "~1 año"),
    12: _entry("Júpiter en Casa 12", "Empatía y desarrollo espiritual. El ego pierde fuerza dictatorial.", ["espiritualidad", "compasión", "retiro"], [], "~1 año"),
}

# =============================================================================
# NODAL TRANSITS
# =============================================================================
NODAL_TRANSITS = {
    "Saturn_conjunction_TrueNode": _entry(
        "Saturno conjunción Nodo Norte",
        "Activa karma positivo de esfuerzos pasados sostenidos. Exige trabajo duro y responsabilidades a largo plazo.",
        ["karma", "responsabilidad", "destino"], ["rigidez", "exceso de carga"], "4-6 meses"
    ),
    "Saturn_conjunction_SouthNode": _entry(
        "Saturno conjunción Nodo Sur",
        "Momento de pagar deudas kármicas. Lecciones de desapego, impermanencia. Excelente para purificación.",
        ["karma", "desapego", "purificación"], ["pérdidas dolorosas", "separaciones forzadas"], "4-6 meses"
    ),
}


# =============================================================================
# THEMATIC CATEGORIES (for report synthesis)
# =============================================================================
THEMATIC_CATEGORIES = {
    "trabajo": {"keywords": ["carrera", "trabajo", "empleo", "profesión", "negocio", "vocación"],
                "danger_transits": ["Urano/Casa 6", "Urano/Casa 10", "Plutón/Casa 6", "Plutón/Casa 10",
                                    "Saturno/Casa 10", "Neptuno/Casa 10"]},
    "amor": {"keywords": ["amor", "romance", "relaciones", "pareja", "matrimonio", "sexualidad"],
             "key_transits": ["Urano→Venus", "Neptuno→Venus", "Plutón→Venus", "Júpiter cj Venus"]},
    "dinero": {"keywords": ["dinero", "finanzas", "economía", "inversiones", "recursos"],
               "expansion": ["Júpiter/Casa 2", "Júpiter/Casa 8"],
               "crisis": ["Saturno/Casa 2", "Saturno/Casa 8", "Neptuno/Casa 2"]},
    "salud": {"keywords": ["salud", "cuerpo", "energía", "vitalidad"],
              "danger": ["Marte+Urano tensos", "Marte+Saturno tensos"]},
    "peligro_fisico": {"transits": ["Marte sq/op Urano", "Marte sq/op Saturno", "Marte sq/op Plutón"]},
}


# =============================================================================
# MASTER LOOKUP
# =============================================================================
TRANSIT_KNOWLEDGE = {
    "Jupiter": {"aspects": JUPITER_ASPECTS, "houses": JUPITER_HOUSES},
    "Saturn": {"aspects": SATURN_ASPECTS, "houses": SATURN_HOUSES},
    "Uranus": {"aspects": URANUS_ASPECTS, "houses": {}},
    "Neptune": {"aspects": NEPTUNE_ASPECTS, "houses": {}},
    "Pluto": {"aspects": PLUTO_ASPECTS, "houses": {}},
    "Mars": {"aspects": MARS_ASPECTS, "houses": {}},
}


def lookup_interpretation(transit_planet: str, natal_point: str,
                          aspect_name: str,
                          house: Optional[int] = None) -> Optional[Dict[str, Any]]:
    """
    Look up the astrological interpretation for a specific transit.

    Args:
        transit_planet: Name of the transiting planet
        natal_point: Name of the natal point being aspected
        aspect_name: Type of aspect (conjunction, square, etc.)
        house: House number the transit planet is passing through

    Returns:
        Dict with titulo, significado, areas, peligros, duracion, consejo
        or None if no interpretation is available
    """
    planet_data = TRANSIT_KNOWLEDGE.get(transit_planet)
    if planet_data is None:
        return None

    # Try aspect-based interpretation first
    aspect_data = planet_data.get("aspects", {}).get(aspect_name, {})
    interpretation = aspect_data.get(natal_point)

    if interpretation is not None:
        result = dict(interpretation)
        # Add house interpretation if available
        if house and planet_data.get("houses", {}).get(house):
            result["house_interpretation"] = planet_data["houses"][house]
        return result

    # If no specific aspect interpretation, try house-based only
    if house and planet_data.get("houses", {}).get(house):
        return dict(planet_data["houses"][house])

    return None


def get_general_principle(key: str) -> Optional[str]:
    """Get a general astrological principle by key."""
    return GENERAL_PRINCIPLES.get(key)


def get_aspect_quality(aspect_name: str) -> Optional[str]:
    """Get the qualitative description of an aspect type."""
    return ASPECT_QUALITIES.get(aspect_name)
