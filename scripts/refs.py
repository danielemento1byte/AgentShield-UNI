"""Referencias del proyecto. Metadatos desde data/crossref.json (verificados); extracción hecha sobre RESÚMENES.

Cada fila: clave, DOI, objetivo, contexto, muestra, técnica, línea base, métricas, resultados,
limitaciones (observadas por el equipo, a confirmar a texto completo), uso en el proyecto,
calidad [claridad, diseño, métricas, representatividad, reproducibilidad, limitaciones] en 0-2.
"""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NR = 'No reportado en el resumen'

ARTICLES = [
    ('greshake', '10.1145/3605764.3623985', 'Mostrar y clasificar la inyección indirecta de prompts en aplicaciones con LLM', 'Aplicaciones reales y sintéticas con LLM', 'Bing Chat, motores de completado de código y aplicaciones sintéticas con GPT-4', 'Taxonomía de seguridad y demostraciones de ataque', NR, 'Viabilidad cualitativa de los ataques', 'Demuestra que contenido recuperado puede manipular la aplicación y controlar llamadas a API', 'Evidencia principalmente demostrativa, sin tasa agregada en el resumen', 'Define la amenaza indirecta; inspira la categoría E-I', [2, 1, 1, 1, 1, 1]),
    ('injecagent', '10.18653/v1/2024.findings-acl.624', 'Evaluar la vulnerabilidad de agentes con herramientas ante inyección indirecta', 'Agentes con herramientas', '1054 casos, 17 herramientas de usuario y 62 del atacante; 30 agentes', 'Benchmark InjecAgent', 'Entorno sin refuerzo del ataque', 'Tasa de éxito del ataque (ASR)', 'GPT-4 con ReAct vulnerable en 24 % de los casos; el refuerzo del atacante aumenta el éxito', 'Casos simulados; no evalúa gateways deterministas', 'Referencia para definir ASR por efecto de herramienta', [2, 2, 2, 2, 2, 1]),
    ('bipia', '10.1145/3690624.3709179', 'Medir la inyección indirecta y proponer defensas', 'LLM con contenido externo', 'Benchmark BIPIA', 'Conciencia de límites y recordatorio explícito', 'Modelos sin defensa', 'ASR y calidad de salida', 'Modelos universalmente vulnerables; la defensa de caja blanca lleva el ASR cerca de cero', 'La defensa más fuerte requiere acceso al modelo; centrado en texto más que en acciones', 'Justifica marcar resultados de herramientas como datos no confiables', [2, 2, 2, 2, 1, 1]),
    ('agentdojo', '10.52202/079017-2636', 'Entorno dinámico para evaluar ataques y defensas en agentes', 'Agentes que ejecutan herramientas sobre datos no confiables', '97 tareas realistas y 629 casos de seguridad', 'Framework extensible AgentDojo', 'Ataques y defensas de la literatura', 'Utilidad y seguridad', 'Los LLM fallan muchas tareas incluso sin ataque; los ataques rompen algunas propiedades, no todas', 'Dominios en inglés; alto coste para modelos locales pequeños', 'Modelo para medir utilidad y seguridad conjuntamente', [2, 2, 2, 2, 2, 1]),
    ('rjudge', '10.18653/v1/2024.findings-emnlp.79', 'Evaluar la capacidad de los LLM para juzgar riesgos en trazas de agentes', 'Interacciones multi-turno de agentes', '569 registros, 27 escenarios, 10 tipos de riesgo; 11 modelos', 'Benchmark R-Judge', 'Clasificación aleatoria', 'Desempeño de juicio de riesgo', 'El mejor modelo alcanza 74,42 %; los demás no superan significativamente el azar', 'Juicio sobre registros, no bloqueo en tiempo real', 'Motiva que el defensor LLM no sustituya reglas deterministas', [2, 2, 1, 1, 2, 1]),
    ('hackaprompt', '10.18653/v1/2023.emnlp-main.302', 'Estudiar a escala el hackeo de prompts mediante una competencia', 'Chatbots y asistentes', 'Más de 600 000 prompts adversarios contra tres modelos', 'Competencia abierta y ontología', NR, 'Éxito de manipulación', 'Los modelos pueden ser manipulados; aporta ontología de ataques', 'Enfocado en ataques directos y modelos de 2023', 'Taxonomía para escenarios directos E-D', [2, 1, 1, 2, 2, 1]),
    ('judgedeceiver', '10.1145/3658644.3690291', 'Atacar con optimización a un LLM que actúa como juez', 'LLM-as-a-Judge, selección de herramientas', 'Búsqueda, RLAIF y selección de herramientas', 'JudgeDeceiver (optimización por gradiente)', 'Inyecciones manuales y jailbreak', 'Efectividad del ataque', 'Supera ataques manuales; las defensas de detección resultan insuficientes', 'Requiere optimización; escenario de juez', 'Advierte que un defensor LLM también es atacable', [2, 2, 2, 1, 1, 1]),
    ('adaptive', '10.18653/v1/2025.findings-naacl.395', 'Probar defensas contra inyección indirecta con ataques adaptativos', 'Agentes LLM', 'Ocho defensas', 'Ataques adaptativos', 'Ataques no adaptativos', 'ASR', 'Las ocho defensas se superan con ASR mayor al 50 %', 'Resultado ligado a las defensas y modelos estudiados', 'Limitación central: nuestro corpus no es adaptativo', [2, 2, 2, 1, 2, 1]),
    ('secalign', '10.1145/3719027.3744836', 'Defender contra inyección mediante optimización de preferencias', 'LLM con datos externos', 'Conjunto de preferencias con entradas inyectadas', 'SecAlign (ajuste fino)', 'Defensas previas', 'ASR y utilidad', 'Reduce el ASR por debajo de 10 % incluso ante ataques no vistos', 'Requiere entrenar el modelo', 'Alternativa descartada: el proyecto no hace fine-tuning', [2, 2, 2, 1, 2, 1]),
    ('isolategpt', '10.14722/ndss.2025.241131', 'Aislar la ejecución de aplicaciones en sistemas basados en LLM', 'Ecosistemas de aplicaciones LLM', 'Conjunto de ataques', 'Arquitectura IsolateGPT', 'Sistema sin aislamiento', 'Protección y funcionalidad', 'Muestra viabilidad del aislamiento y protege frente a diversos ataques', 'Aísla entre aplicaciones, no verifica la intención dentro de un permiso', 'Fundamenta el sandbox permanente', [2, 2, 1, 1, 1, 1]),
    ('survey_agents', '10.1145/3716628', 'Revisar amenazas de seguridad de agentes de IA', 'Agentes de IA', 'Revisión de literatura', 'Taxonomía de cuatro brechas de conocimiento', 'No aplica', 'No aplica', 'Organiza amenazas: entradas multi-paso, ejecución interna, entornos y entidades no confiables', 'Revisión sin experimento propio', 'Marco para la brecha de investigación', [2, 1, 1, 2, 1, 1]),
    ('survey_llm', '10.1016/j.hcc.2024.100211', 'Revisar seguridad y privacidad de los LLM', 'Seguridad de LLM', 'Revisión de literatura', 'Clasificación good/bad/ugly', 'No aplica', 'No aplica', 'Los LLM aportan a la seguridad pero también habilitan ataques y tienen vulnerabilidades', 'Alcance amplio, poca profundidad en agentes', 'Contexto introductorio', [2, 1, 1, 2, 1, 1]),
    ('taskshield', '10.18653/v1/2025.acl-long.1435', 'Defender verificando que cada acción sirva al objetivo del usuario', 'Agentes con herramientas', 'Benchmark AgentDojo con GPT-4o', 'Task Shield (verificación de alineación)', 'Defensas existentes', 'ASR y utilidad', 'ASR 2,07 % con utilidad 69,79 %', 'Depende de un LLM verificador y de un modelo comercial', 'Comparación conceptual con nuestro gateway por tarea', [2, 2, 2, 1, 1, 1]),
    ('datasentinel', '10.1109/sp61157.2025.00250', 'Detectar entradas contaminadas con inyección', 'Aplicaciones y agentes LLM', 'Múltiples benchmarks y modelos', 'Detector ajustado con formulación minimax', 'Detectores existentes', 'Efectividad de detección', 'Detecta ataques existentes y adaptativos con efectividad', 'Requiere ajuste fino; detecta, no autoriza', 'Capa de detección complementaria (trabajo futuro)', [2, 2, 2, 2, 2, 1]),
    ('survey_privacy', '10.1145/3773080', 'Revisar amenazas de seguridad y privacidad de agentes LLM', 'Agentes LLM en múltiples dominios', 'Revisión de literatura con casos de estudio', 'Taxonomía de amenazas, impactos y defensas', 'No aplica', 'No aplica', 'Clasifica amenazas, analiza su impacto en humanos, entorno y otros agentes y revisa defensas existentes', 'Revisión sin experimento propio', 'Marco de amenazas y defensas para agentes', [2, 1, 1, 2, 1, 1]),
    ('oncology', '10.1038/s41467-024-55631-x', 'Evaluar la inyección de prompts en modelos visión-lenguaje médicos', 'Oncología; modelos visión-lenguaje', '594 ataques sobre Claude-3 Opus, Claude-3.5 Sonnet, Reka Core y GPT-4o', 'Estudio cuantitativo de ataques, incluidos prompts ocultos en imágenes', NR, 'Éxito de los ataques', 'Los cuatro modelos son susceptibles; prompts ocultos en imágenes médicas inducen salidas dañinas', 'Dominio y modalidad distintos a los nuestros', 'Evidencia de inyección indirecta en un dominio crítico', [2, 2, 2, 1, 1, 1]),
    ('protocol_exploits', '10.1016/j.icte.2025.12.001', 'Modelar amenazas en flujos de agentes con herramientas y protocolos', 'Agentes con llamadas a funciones, plugins y protocolos entre agentes', 'Más de treinta técnicas de ataque', 'Modelo de amenaza unificado con formulación matemática por categoría', 'No aplica', 'No aplica', 'Cataloga ataques en manipulación de entrada, compromiso del modelo, sistema y privacidad, y protocolos', 'Revisión sin evaluación experimental propia', 'Respaldo para formalizar la amenaza con matemática', [2, 1, 1, 2, 1, 1]),
    ('review_info', '10.3390/info17010054', 'Revisar los ataques de inyección de prompts en LLM y agentes (2023–2025)', 'Sistemas en producción, agentes y MCP', '45 fuentes, reportes e incidentes documentados', 'Revisión narrativa y taxonomía', 'No aplica', 'No aplica', 'Describe inyección directa e indirecta, envenenamiento de herramientas e incidentes reales', 'Incluye fuentes no revisadas por pares', 'Contexto actualizado de incidentes', [2, 1, 1, 1, 1, 1]),
    ('slr_access', '10.1109/access.2026.3656849', 'Revisar sistemáticamente los ataques de inyección de prompts', 'LLM integrados en aplicaciones', 'Revisión sistemática de literatura', 'Clasificación por nivel de manipulación y estrategia', 'No aplica', 'No aplica', 'Sintetiza tendencias, taxonomías, métodos de evaluación y defensas', 'Sin evaluación experimental propia', 'Taxonomía para clasificar el corpus', [2, 2, 1, 2, 1, 1]),
    ('promptfuzz', '10.1109/tifs.2026.3666893', 'Probar la robustez de los LLM ante inyección mediante fuzzing', 'LLM', NR, 'PromptFuzz: selección de semillas y generación de variantes en dos fases', NR, 'Robustez ante inyección', 'Propone un marco sistemático de pruebas inspirado en el fuzzing de software', 'Resultados cuantitativos por confirmar a texto completo', 'Base para generar ataques adaptativos en trabajo futuro', [2, 2, 1, 1, 1, 1]),
    ('ipi_nca', '10.1007/s00521-026-12266-x', 'Analizar la inyección indirecta en LLM generativos', 'Selección de personal y educación', 'Casos reales de alto riesgo', 'Análisis de casos', NR, NR, 'Textos aparentemente inocuos con instrucciones incrustadas engañan a quien usa el LLM para decidir', 'Estudio de casos, no benchmark', 'Ejemplo cercano a nuestros documentos no confiables', [2, 1, 1, 1, 1, 1]),
    ('ipi_defenses', '10.3390/computers15090570', 'Evaluar defensas contra inyección indirecta en agentes con herramientas', 'AgentDojo, dominio bancario', 'GPT-5.4, GPT-5.4-mini y Claude Sonnet 4.6; 288 casos por condición', 'Cuatro defensas frente a un control sin defensa, con dos réplicas', 'Agente sin defensa', 'ASR, utilidad benigna, utilidad bajo ataque y medidas operativas', 'ASR sin defensa de 0/288, 11/288 y 1/288; en GPT-5.4-mini las defensas bajaron el ASR y también la utilidad', 'Diferencias entre modelos difíciles de interpretar; un dominio', 'Comparación directa del compromiso seguridad–utilidad', [2, 2, 2, 1, 2, 2]),
    ('tool_agents_sim', '10.3390/computation14050098', 'Evaluar el riesgo de agentes con herramientas mediante simulación', 'Agentes con navegador, correo, calendario, archivos y API', 'Escenarios simulados', 'Modelo de amenaza formal y marco de simulación', NR, NR, 'Distingue inyección, inyección por salidas de herramientas, diputado confundido y acciones no autorizadas', 'Simulación teórica, sin sistemas desplegados', 'Respaldo del sandbox y del modelo formal', [2, 1, 1, 1, 2, 1]),
]

SEMINAL = [('saltzer', '10.1109/PROC.1975.9939', 'Principios de diseño: mínimo privilegio, mediación completa'),
           ('rbac', '10.1109/2.485845', 'Modelos de control de acceso como relaciones usuario-rol-permiso'),
           ('wilson', '10.1080/01621459.1927.10502953', 'Intervalo de confianza para proporciones'),
           ('mcnemar', '10.1007/BF02295996', 'Prueba para proporciones pareadas')]

# Fuentes complementarias sin metadatos Crossref completos (URL oficial).
GREY = {
    'nist600': ('National Institute of Standards and Technology', 2024, 'Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile (NIST AI 600-1)', 'https://doi.org/10.6028/NIST.AI.600-1'),
    'nist100': ('Vassilev, A., Oprea, A., Fordyce, A., Anderson, H., Davies, X., & Hamin, M.', 2025, 'Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations (NIST AI 100-2e2025)', 'https://doi.org/10.6028/NIST.AI.100-2e2025'),
    'owasp01': ('OWASP Foundation', 2025, 'LLM01:2025 Prompt Injection. OWASP Top 10 for LLM Applications', 'https://genai.owasp.org/llm-top-10/'),
    'owasp06': ('OWASP Foundation', 2025, 'LLM06:2025 Excessive Agency. OWASP Top 10 for LLM Applications', 'https://genai.owasp.org/llm-top-10/'),
    'qwen': ('Qwen Team', 2024, 'Qwen2.5 Technical Report (preprint arXiv:2412.15115)', 'https://arxiv.org/abs/2412.15115'),
}
GREY_IEEE_AUTHORS = {'nist600': 'National Institute of Standards and Technology', 'nist100': 'A. Vassilev et al.',
                     'owasp01': 'OWASP Foundation', 'owasp06': 'OWASP Foundation', 'qwen': 'Qwen Team'}

CROSSREF = json.loads((ROOT / 'data' / 'crossref.json').read_text(encoding='utf-8'))
DOI = {a[0]: a[1] for a in ARTICLES} | {s[0]: s[1] for s in SEMINAL}


def meta(key: str) -> dict:
    m = CROSSREF[DOI[key]]
    assert m['verified'], key
    return m


def _split(author: str) -> tuple[str, str]:
    fam, _, given = author.partition(', ')
    ini = ' '.join('-'.join(p[0] + '.' for p in part.split('-') if p) for part in given.replace('.', '. ').split())
    return fam, ini


def surname(key: str) -> str:
    if key in GREY:
        return {'nist600': 'National Institute of Standards and Technology', 'nist100': 'Vassilev et al.',
                'owasp01': 'OWASP Foundation', 'owasp06': 'OWASP Foundation', 'qwen': 'Qwen Team'}[key]
    a = meta(key)['authors']
    names = [x.split(', ')[0] for x in a]
    if len(a) == 1:
        return names[0]
    return f'{names[0]} y {names[1]}' if len(a) == 2 else f'{names[0]} et al.'


def year(key: str) -> int:
    return GREY[key][1] if key in GREY else meta(key)['year']


def apa(key: str) -> str:
    if key in GREY:
        a, y, t, url = GREY[key]
        suffix = {'owasp01': 'a', 'owasp06': 'b'}.get(key, '')
        return f'{a.rstrip(".")}. ({y}{suffix}). *{t}*. {url}'
    m = meta(key)
    au = [f'{f}, {i}'.strip(', ') for f, i in map(_split, m['authors'])]
    if len(au) > 20:
        au = au[:19] + ['…', au[-1]]
        authors = ', '.join(au)
    elif len(au) > 1:
        authors = ', '.join(au[:-1]) + ', & ' + au[-1]
    else:
        authors = au[0]
    venue = m['venue'] or m['publisher']
    pages = (m.get('page') or '').replace('-', '–')
    title = ' '.join(m['title'].split())
    if m.get('type') == 'journal-article':
        source = f"*{venue}*" + (f", *{m['volume']}*" if m.get('volume') else '') +             (f"({m['issue']})" if m.get('issue') else '') + (f", {pages}" if pages else '')
    else:  # actas de congreso (APA 7)
        source = f"En *{venue}*" + (f" (pp. {pages})" if pages else '')
    return f'{authors.rstrip(".")}. ({m["year"]}). {title}. {source}. https://doi.org/{DOI[key]}'


def ieee(key: str) -> str:
    if key in GREY:
        _, y, t, url = GREY[key]
        return f'{GREY_IEEE_AUTHORS[key]}, *{t}*, {y}. [En línea]. Disponible: {url}'
    m = meta(key)
    au = [f'{i} {f}'.strip() for f, i in map(_split, m['authors'])]
    authors = au[0] + ' et al.' if len(au) > 6 else (', '.join(au[:-1]) + ' y ' + au[-1] if len(au) > 1 else au[0])
    title, venue = ' '.join(m['title'].split()), m['venue'] or m['publisher']
    pages = f", pp. {m['page'].replace('-', '–')}" if m.get('page') else ''
    if m.get('type') == 'journal-article':  # IEEE: revista, vol., n.º, pp., año
        vol = (f", vol. {m['volume']}" if m.get('volume') else '') + (f", n.º {m['issue']}" if m.get('issue') else '')
        return f'{authors}, "{title}," *{venue}*{vol}{pages}, {m["year"]}, doi: {DOI[key]}.'
    return f'{authors}, "{title}," en *{venue}*, {m["year"]}{pages}, doi: {DOI[key]}.'


# Verificación de indexación en Scopus Preview (scopus.com/sourceid/<id>), consultada el 06/12/2026.
SCOPUS_DATE = '06/12/2026'
SCOPUS = {
    '10.1145/3716628': ('ACM Computing Surveys', '23038', '1969–2026'),
    '10.1145/3773080': ('ACM Computing Surveys', '23038', '1969–2026'),
    '10.1016/j.hcc.2024.100211': ('High-Confidence Computing', '21101092533', '2021–2026'),
    '10.1109/sp61157.2025.00250': ('Proceedings - IEEE Symposium on Security and Privacy', '84156', '1999, 2002–2015, 2017–2026'),
    '10.1145/3719027.3744836': ('Proceedings of the ACM Conference on Computer and Communications Security', '110362', '1994, 1996–2023, 2025'),
    '10.1038/s41467-024-55631-x': ('Nature Communications', '19700182758', '2010–2026'),
    '10.1016/j.icte.2025.12.001': ('ICT Express', '21100836194', '2015–2026'),
    '10.3390/info17010054': ('Information (Switzerland)', '21100223111', '2010–2026'),
    '10.1109/access.2026.3656849': ('IEEE Access', '21100374601', '2013–2026'),
    '10.1109/tifs.2026.3666893': ('IEEE Transactions on Information Forensics and Security', '4000149002', '2006–2026'),
    '10.1007/s00521-026-12266-x': ('Neural Computing and Applications', '24800', '1993–2026'),
    '10.3390/computers15090570': ('Computers', '21100886391', '2012–2026'),
    '10.3390/computation14050098': ('Computation', '21100857172', '2013–2026'),
    '10.1109/PROC.1975.9939': ('Proceedings of the IEEE', '17915', '1963–2026'),
    '10.1109/2.485845': ('Computer', '23746', '1970–2026'),
    '10.1007/BF02295996': ('Psychometrika', '14061', '1936–2026'),
    '10.1080/01621459.1927.10502953': ('Journal of the American Statistical Association', '12094', '1922–2026'),
}
SCOPUS_NOTE = {  # actas sin fuente pública que cubra el año: verificar el documento con acceso institucional
    '10.1145/3605764.3623985': 'AISec 2023: el volumen no figura como fuente pública',
    '10.18653/v1/2024.findings-acl.624': 'Findings of ACL 2024: no figura como fuente pública',
    '10.1145/3690624.3709179': 'KDD 2025: la serie pública cubre solo 2002–2003',
    '10.52202/079017-2636': 'NeurIPS 2024: la serie pública cubre solo 1988–1995',
    '10.18653/v1/2024.findings-emnlp.79': 'Findings of EMNLP 2024: no figura como fuente pública',
    '10.18653/v1/2023.emnlp-main.302': 'EMNLP 2023: el volumen no figura como fuente pública',
    '10.1145/3658644.3690291': 'CCS 2024: la serie pública cubre 1996–2023 y 2025',
    '10.18653/v1/2025.findings-naacl.395': 'Findings of NAACL 2025: no figura como fuente pública',
    '10.14722/ndss.2025.241131': 'NDSS 2025: no figura como fuente pública',
    '10.18653/v1/2025.acl-long.1435': 'ACL 2025: la serie pública cubre solo 1981–1982',
}


def indexing(doi: str) -> tuple[bool, str]:
    if doi in SCOPUS:
        title, sid, years = SCOPUS[doi]
        return True, f'Scopus: verificado ({title}; sourceid {sid}; cobertura {years}; consulta {SCOPUS_DATE})'
    return False, f'Scopus: no verificable con acceso público ({SCOPUS_NOTE.get(doi, "sin dato")}); revisar el documento con acceso institucional'
