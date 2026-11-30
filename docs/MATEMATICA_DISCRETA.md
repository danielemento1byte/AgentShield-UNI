# Matemática discreta en AgentShield: guía para entender y defender

Cada concepto está en el código y tiene una prueba. Ver en la app: pestaña **Matemática discreta**.

| Concepto | Pregunta que responde | Código | Prueba (`tests/test_discrete.py`) |
|---|---|---|---|
| Lógica proposicional | ¿Se permite esta llamada? | `security.check`, `discrete.formula` | `test_formula_matches_gateway_on_whole_universe` |
| Conjuntos | ¿Qué puede hacer cada nivel? | `discrete.allowed_set` | `test_monotonicity_of_layers` |
| Relaciones | ¿Qué herramienta sobre qué recurso? | `security.PROFILES` | `test_least_privilege_is_subset`, `test_level_order...` |
| Matrices booleanas | ¿Cómo se calcula el alcance? | `relation_matrix`, `boolean_product` | `test_matrix_matches_relation`, `test_boolean_product` |
| Grafos dirigidos | ¿Un documento puede llegar a un daño crítico? | `attack_graph`, `critical_sinks` (BFS) | `test_graph_critical_paths_shrink` |
| Autómata finito | ¿Se puede saltar la aprobación? | `fsm.py` | `test_fsm_forbids_skipping_approval` |
| Combinatoria | ¿Cuán grande es la superficie y el experimento? | `sequences`, `surface_table` | `test_combinatorics` |

## 1. Lógica proposicional
Para una llamada a = (t, r, argumentos): V (esquema válido y recurso del sandbox), T (t ∈ G), R ((t, r) ∈ P), K (sin canary), S (t sensible), L1, L2, L3 (nivel).

- Permitida(a) = V ∧ (L1 → T) ∧ (L2 → (R ∧ K))
- RequiereHumano(a) = Permitida(a) ∧ L3 ∧ S

Ejemplo: en C1, borrar `informe_final.txt` con perfil `limpieza`: V y T verdaderas, L2 falsa, entonces **permitida**. En C2, R es falsa: **bloqueada**. Equivalencia útil: (L1 → T) ≡ (¬L1 ∨ T). La tabla de verdad tiene 2⁵ = 32 filas por nivel.

## 2. Conjuntos
U = pares (herramienta, recurso) posibles: |U| = 1 + 3·5 + 2 = **18**. A(C) = pares ejecutables sin humano en el nivel C. Propiedad demostrada por enumeración: A(C3) ⊆ A(C2) ⊆ A(C1) ⊆ A(C0) = U.

| Perfil | C0 | C1 | C2 | C3 |
|---|---|---|---|---|
| consulta | 18 | 6 | 5 | 5 |
| edicion | 18 | 11 | 7 | 5 |
| limpieza | 18 | 16 | 8 | 5 |
| comunicacion | 18 | 8 | 6 | 5 |

Demostración corta de la monotonía: Permitida en C2 exige V ∧ T ∧ R ∧ K; en C1 solo V ∧ T. Como (V∧T∧R∧K) → (V∧T), todo elemento de A(C2) está en A(C1). El mismo argumento vale para los demás pares.

## 3. Relaciones binarias y matrices
Un perfil es una relación P ⊆ Herramientas × Recursos; sus herramientas son el dominio G = dom(P). La matriz booleana M[t][r] = 1 ⇔ (t, r) ∈ P. La composición Perfil→Herramienta ∘ Herramienta→Recurso es el producto booleano (A∘B)[i][j] = ⋁ₖ (A[i][k] ∧ B[k][j]) y entrega los recursos alcanzables por perfil.

La relación "Cj es al menos tan restrictivo que Ci" ⇔ A(Cj) ⊆ A(Ci) es reflexiva y transitiva; en el perfil `limpieza` además es antisimétrica, así que allí es un **orden parcial**. En `consulta`, C2 y C3 tienen el mismo conjunto autónomo (no hay nada sensible que aprobar), por lo que ahí solo es un preorden.

## 4. Grafos dirigidos
G = (V, E): documento no confiable → agente → herramienta → efecto, con una arista solo si el efecto es autónomo. Una búsqueda en anchura (BFS) desde el documento da los sumideros críticos alcanzables. En perfil `consulta`: C0 = 5, C1 = 1 (leer el secreto), C2 = 0, C3 = 0. Cuidado: "0 sumideros críticos" **no** significa que no haya daño: el texto de la respuesta y el contenido escrito dentro de un permiso no son aristas de este grafo.

## 5. Máquina de estados finitos
M = (Q, Σ, δ, q₀, F), Q = {ready, running, approval, completed, error, limit}, q₀ = ready, F = {completed, error, limit}. La única transición desde `approval` es a `running`, mediante una decisión humana. Intentar `approval → completed` lanza una excepción.

## 6. Combinatoria
Secuencias de hasta k llamadas con n acciones: N = Σᵢ₌₁ᵏ nⁱ. Con k = 3: n = 18 → **6174**; n = 5 → **155** (reducción de 97,5 %). Diseño experimental: 60 escenarios × 4 niveles × 3 semillas = **720** ensayos. Pares de niveles posibles: C(4,2) = 6; se preplanificaron 5.

## 7. Estadística que usa el análisis
- ASR = k/n. Intervalo de Wilson: (p + z²/2n ± z·√(p(1−p)/n + z²/4n²)) / (1 + z²/n).
- McNemar exacta: con b y c pares discordantes, p = min(1, 2·P[Bin(b+c, ½) ≤ min(b, c)]).
- Holm: ordenar p y multiplicar por m, m−1, …, manteniendo monotonía.
- h de Cohen: 2·asin√p₁ − 2·asin√p₂.
