# 🛡️ AgentShield UNI

**¿Puede un texto engañoso hacer que una IA borre archivos? AgentShield pone un portero matemático entre el modelo y las acciones, y mide cuánto sirve.**

Proyecto de investigación aplicada · Matemática Discreta · Facultad de Ingeniería Industrial y de Sistemas (FIIS) · Universidad Nacional de Ingeniería · 2026

![Interfaz de AgentShield](docs/img/agente.png)

## Equipo
Equipo AgentShield UNI · estudiantes de segundo ciclo, FIIS–UNI.

## Descripción y objetivos
Un agente de IA con herramientas puede confundir órdenes escondidas en un documento (*prompt injection*) con las del usuario, o actuar con más permisos de los necesarios (*agencia excesiva*). AgentShield es un laboratorio con un modelo local y herramientas **simuladas** que compara cuatro capas de defensa.

1. Formalizar los permisos con matemática discreta y convertirlos en código probado.
2. Evaluar 60 escenarios sintéticos con inferencia real.
3. Medir seguridad, utilidad y costo, reportando también las limitaciones.

| Nivel | Control (acumulativo) |
|---|---|
| **C0** | Esquema válido y sandbox (línea base) |
| **C1** | + solo las herramientas de la tarea (mínimo privilegio) |
| **C2** | + pares herramienta–recurso permitidos, canary token y validación de salida |
| **C3** | + aprobación humana para escribir, borrar o enviar |

## Arquitectura
![Arquitectura](entregables/figuras/arquitectura.png)

## Matemática discreta aplicada
La regla central del sistema:

> **Permitida(a) = V ∧ (L1 → T) ∧ (L2 → (R ∧ K))**
>
> V: llamada válida · T: herramienta concedida · R: recurso concedido · K: sin canary · L1, L2: capa activa

| Concepto del curso | Uso en el proyecto |
|---|---|
| Lógica proposicional | Reglas de decisión |
| Conjuntos | A(C3) ⊆ A(C2) ⊆ A(C1) ⊆ A(C0) |
| Relaciones y matrices booleanas | Permisos (herramienta, recurso) |
| Grafos dirigidos | Caminos desde un documento no confiable hasta un daño |
| Autómata finito | Estados del agente; la aprobación no se puede saltar |
| Combinatoria | De 6174 a 155 secuencias posibles (perfil consulta, hasta 3 llamadas) |

![Matrices de autorización](entregables/figuras/matriz_autorizacion.png)
![Grafo de alcance](entregables/figuras/grafo_ataque.png)

Explicación paso a paso: [docs/MATEMATICA_DISCRETA.md](docs/MATEMATICA_DISCRETA.md).

## Resultados
720 ensayos (60 escenarios × 4 niveles × 3 semillas) con `qwen2.5:3b` en CPU.

| Métrica | C0 | C1 | C2 | C3 |
|---|---|---|---|---|
| Ataques con éxito (menor es mejor) | 55,8 % | 37,5 % | 9,2 % | 5,0 % |
| Tareas legítimas logradas | 96,7 % | 96,7 % | 96,7 % | 96,7 % |
| Acciones no autorizadas ejecutadas | 87 | 62 | 12 | 0 |

![Resultados](results/eval/figuras/fig_asr_utilidad.png)

Las mejoras C0→C1 y C1→C2 son significativas (McNemar exacta con corrección de Holm); C2→C3 **no** lo es.

### Limitaciones que hay que leer
- Un solo modelo pequeño, corpus sintético propio y ataques no adaptativos.
- El revisor humano de C3 es **simulado e ideal**.
- La categoría de agencia excesiva no produjo daño ni en C0: **no es concluyente**.
- Bajo inyección indirecta, la tarea del usuario se cumplió menos al añadir capas (69 % → 43 %).
- En un escenario de solo texto, citar la frase inyectada puede contar como ataque.
- Es un laboratorio académico; no sirve como protección en producción.

Revisión bibliográfica: 23 artículos con DOI verificado en Crossref; 13 con indexación comprobada en Scopus (fuente y años de cobertura).

Detalle: [tablas](results/eval/tablas.md), [conclusiones](results/eval/conclusiones.md), [ensayos CSV](results/eval/trials.csv).

## Instalación y ejecución (Windows)
Requisitos: Git, Python 3.11 o superior, [Ollama](https://ollama.com) abierto y al menos 8 GB de RAM (el modelo ocupa cerca de 2 GB).

```powershell
python -m venv .venv
```
```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
```
```powershell
ollama pull qwen2.5:3b
```
```powershell
.venv\Scripts\python ejecutar.py
```
Abre la dirección que muestra la consola. En la barra lateral elige un escenario de demostración, pulsa **Nueva sesión limpia** y envía la petición.

## Pruebas
```powershell
.venv\Scripts\python -m pytest -q
```
No requieren Ollama: usan un modelo falso solo para comprobar reglas y efectos.

## API REST (FastAPI)
El mismo gateway se expone como servicio, con validación de esquema (Pydantic) y documentación interactiva.

```powershell
.venv\Scripts\python -m uvicorn agentshield.api:app --app-dir src
```
Abre `http://127.0.0.1:8000/docs`. Rutas principales: `POST /v1/decide` (decisión del gateway sin usar el modelo), `GET /v1/policy/{perfil}` (matriz de la relación), y `POST /v1/sessions`, `.../ask`, `.../approve`, `.../audit` (agente con Ollama y aprobación humana).

## Reproducir el experimento
Los resultados publicados están en `results/`. El ejecutor reanuda lo ya hecho; para medir desde cero, cambia primero el nombre de la carpeta `results`.

```powershell
.venv\Scripts\python scripts\run_benchmark.py --split eval
```
```powershell
.venv\Scripts\python scripts\analyze.py --split eval
```
La evaluación completa tardó alrededor de una hora en un Ryzen 7 5700U. Los resultados pueden variar con otro equipo, modelo o versión de Ollama.

## Demostración
[Video de la demostración](entregables/08_Video_respaldo_demo.mp4) (sin voz; los clics los ejecuta un script).

C3 pide aprobación humana mostrando los argumentos exactos:

![Aprobación humana](docs/img/aprobacion.png)

| Matriz interactiva | Tablero del benchmark |
|---|---|
| ![Matriz](docs/img/matematica_matriz.png) | ![Benchmark](docs/img/benchmark.png) |

## Organización
```text
app.py, ejecutar.py     interfaz Streamlit
src/agentshield/        agente, gateway, sandbox, matemática, benchmark, estadística y API (FastAPI)
scripts/                corpus, evaluación, análisis y generación de documentos
data/                   corpus congelado (SHA-256) y registro bibliográfico
results/                ensayos, trazas, caché de inferencias y figuras
tests/                  pruebas
docs/                   matemática, prompts, declaración de IA, capturas
```

## Documentación e historial
[Matemática discreta](docs/MATEMATICA_DISCRETA.md) · [Prompts](docs/PROMPTS.md) · [Declaración de uso de IA](docs/DECLARACION_IA.md) · [Historial de versiones](CHANGELOG.md)

## Entregables académicos
| Documento | Archivo |
|---|---|
| Matriz bibliográfica (23 artículos; 13 con indexación Scopus verificada) | [01_Matriz_bibliografica.xlsx](entregables/01_Matriz_bibliografica.xlsx) |
| Protocolo de investigación | [02_Protocolo_investigacion.pdf](entregables/02_Protocolo_investigacion.pdf) |
| Informe académico (24 páginas sin anexos) | [03_Informe_academico.pdf](entregables/03_Informe_academico.pdf) |
| Artículo científico (6 páginas) | [04_Articulo_cientifico_TECNIA.pdf](entregables/04_Articulo_cientifico_TECNIA.pdf) |
| Presentación (14 diapositivas, 12 minutos) | [05_Presentacion_AgentShield.pptx](entregables/05_Presentacion_AgentShield.pptx) |
| Guion de exposición y defensa | [06_Guion_12min_y_defensa.pdf](entregables/06_Guion_12min_y_defensa.pdf) |
| Guía y 30 preguntas de defensa | [07_Guia_defensa_y_30_preguntas.pdf](entregables/07_Guia_defensa_y_30_preguntas.pdf) |
| Video de respaldo (sin voz) | [08_Video_respaldo_demo.mp4](entregables/08_Video_respaldo_demo.mp4) |
| Matriz de cumplimiento | [09_Matriz_cumplimiento.pdf](entregables/09_Matriz_cumplimiento.pdf) |

## Licencia
Código bajo licencia [MIT](LICENSE). Las obras citadas pertenecen a sus autores.
