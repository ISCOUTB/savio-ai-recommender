# AGENTS.md — Savio AI Recommender

PoC academica en espanol: subsistema de recomendacion con SLMs locales (Ollama, sin APIs comerciales). Repo mayormente de documentacion organizada por entregas y sprints; el codigo ejecutable es minimo.

**Foco actual: Entrega 3 (en curso).** Backend de consola que recibe puntajes brutos de CHASIDE, Felder-Silverman (ILS) y Personalidad y genera un perfil integrado con un SLM ajustado, cuantizado a GGUF y ejecutado solo en CPU. Alcance, issues (E3-01 a E3-10) y estado: `docs/entregas/entrega-3-interpretacion-psicometrica/README.md`. El recomendador (Entrega 1) y el Prompt Builder con feedback (Entrega 2) siguen en el repo, pero ya no son el foco.

## Reglas de oro para agentes

1. **Nunca ejecutar mutaciones de git** (`commit`, `push`, `reset`, `rebase`) sin aprobacion explicita del usuario en esa peticion. Proponer el mensaje y esperar el "si". Ademas estan bloqueadas via `permissions` en `opencode.jsonc`.
2. **No borrar archivos ni carpetas.** Si algo parece obsoleto, proponerlo especificando que y esperar aprobacion.
3. **No fabricar ni editar datos de medicion:** `benchmarks/resultados/`, `benchmarks/equipos/` y `prompts/salidas-respaldo/` son evidencia medida por el equipo. Nunca cambiar cifras a mano.
4. **Verificar antes de afirmar:** ejecutar el comando (script, doctor, validacion) antes de decir que algo funciona.
5. **Cambios minimos:** tocar solo lo que pide la tarea; no reorganizar, renombrar ni formatear archivos ajenos.

### Reglas adicionales de Entrega 3

- **No alterar los instrumentos:** puntajes siempre enteros y en su rango nativo (CHASIDE interes 0-10, aptitud 0-4, total 0-14; ILS 0-11 y cada par suma 11; Personalidad 0-9 por polo). Prohibido reescalar a 1.0-5.0 o crear indices como `autonomia`. `escala-canonica.md` es historica de E2; rige `docs/especificaciones/baremos-psicometricos.md`.
- **Datos reales solo en local:** `perfiles/reales/`, `datos/reales/` y `salidas/reales/` estan en `.gitignore`. No versionarlos, no copiar su contenido a docs o issues ni enviarlo a servicios externos, lo que incluye a un agente con modelo en la nube: no abrir esos archivos. Para pruebas usar `perfiles/brutos/` (sinteticos). Detalle: `lineamientos-datos-psicometricos.md`.
- **Tambien son evidencia medida** (aplica la regla 3): `salidas/e3/` y las cifras y hashes de `experimentos/bitacora.md` y `datos/corpus/manifiesto*.json`.
- **Salida no clinica:** toda interpretacion lleva el aviso de `poc_slm/guardrail_etico.py`, sin diagnosticos ni tipos MBTI de 4 letras.

## Uso de IA y orquestacion

### Autoria

- **El autor es el humano:** el autor y responsable de cada cambio es la persona duena de la cuenta. Una IA nunca va como autor ni con `Co-Authored-By`.
- **Trailer `Assisted-by`:** cada commit hecho con IA lleva `Assisted-by: AGENTE:MODELO` del agente que escribio ese codigo, no del que coordino o reviso (ej. `Assisted-by: Antigravity:Gemini`).
- **Descripcion del PR:** dice quien implemento, quien coordino y reviso, y que el humano reviso y aprobo el cambio.

### Orquestacion

- **Brief obligatorio:** ningun coordinador despacha un worker sin un brief con: contexto, **lista cerrada** de archivos que puede editar, **fuera de alcance** explicito, verificaciones exactas (comandos) y formato del informe.
- **El humano ve el brief antes:** el coordinador le muestra el brief al humano antes de enviarlo.
- **El worker no publica:** nunca hace push, PR ni merge. El merge lo hace el humano.

## Idioma y estilo

- Todo el contenido (docs, codigo, comentarios, commits) es en español y **sin tildes/ ni caracteres especiales** (`Descripcion`, `recomendacion`). Mantener esa convencion al editar.
- Los scripts Python fuerzan `sys.stdout.reconfigure(encoding="utf-8")` por PowerShell en Windows; no quitarlo.

## Comandos clave (Windows, desde la raiz del repo)

```bash
# Setup (Python 3.11+)
.venv\Scripts\activate
pip install -r requirements.txt      # requests + psutil + jsonschema

# Prerequisito: Ollama corriendo en localhost:11434 y modelo descargado
ollama pull qwen2.5:1.5b

# Recomendador de Entrega 1
python poc_slm/recommender.py --escenario bajo_desempeno
python poc_slm/recommender.py --escenario A_nota_baja --refuerzo --guardar salidas/x.md
python poc_slm/recommender.py --escenario A_nota_baja --refuerzo --mensaje "Dame la solucion"  # prueba adversarial

# Benchmarks (Sprint 4)
pip install -r benchmarks/requirements.txt
python benchmarks/benchmark.py --modos cpu --repeticiones 5 --modelos qwen2.5:3b

# Moodle local (habilitador de Entrega 2, no es el nucleo)
cd moodle && docker compose up -d
```

### Interpretador de Entrega 3 (E3-07)

```bash
# Sin Ollama: valida el perfil y muestra el prompt
python poc_slm/interpretador.py --perfil perfiles/brutos/ejemplo-perfil-bruto-dominante.json --dry-run

# Con Ollama y el modelo base (default: qwen2.5:1.5b)
python poc_slm/interpretador.py --perfil perfiles/brutos/ejemplo-perfil-bruto-dominante.json

# Con el GGUF ajustado de E3-08: lo importa como savio-e3-<8 hex del SHA-256> y lo usa
python poc_slm/interpretador.py --perfil perfiles/brutos/ejemplo-perfil-bruto-dominante.json --gguf modelos/modelo-q4_k_m.gguf
```

- `modelos/` no se versiona: hay que pedir el GGUF al equipo. Si ya esta importado, usar `--modelo savio-e3-9ed11dcc`. `--gguf` y `--modelo` son excluyentes.
- Otras opciones: `--salida-dir <carpeta>` (exporta `<id>.md` y `<id>.json`, y sobrescribe si existen), `--reintentos N`, `--max-tokens N` y `--refuerzo-baremos` (experimental, no aprobado; no activarlo por defecto).
- Codigo de salida 1 = respuesta rechazada, no se exporta. **`Validacion : OK` no significa contenido correcto:** solo cubre estructura, aviso y errores numericos evidentes. El modelo ajustado todavia confunde bandas y polos; leer la salida contra los baremos.

### Demo de Entrega 3

La demo es una ventana Tkinter con los tres perfiles sinteticos contrastantes (dominante, brecha y plano). Guion de presentacion: `poc_slm/GUIA_DEMO.md`. E3-10 (#53) sigue pendiente.

```bash
python poc_slm/demo_local.py                          # modelo por defecto: savio-e3-9ed11dcc
python poc_slm/demo_local.py --modelo qwen2.5:1.5b    # otro modelo ya instalado
```

- Necesita escritorio. "Generar en vivo" necesita Ollama con el modelo ya importado: la demo no descarga modelos ni cambia al base si falta.
- Plan B sin Ollama: "Ver respuesta guardada" lee `salidas/e3/ajustado/` y la marca como GUARDADA; solo sirve con el modelo por defecto.
- No escribe archivos ni corrige el texto del modelo. La auditoria que muestra es parcial y no sustituye la revision humana.

Alternativa por consola, que si exporta las salidas:

```bash
python poc_slm/interpretador.py --perfil perfiles/brutos/ejemplo-perfil-bruto-dominante.json --modelo savio-e3-9ed11dcc --salida-dir poc_slm/salidas/demo-e3
python poc_slm/interpretador.py --perfil perfiles/brutos/ejemplo-perfil-bruto-brecha.json --modelo savio-e3-9ed11dcc --salida-dir poc_slm/salidas/demo-e3
python poc_slm/interpretador.py --perfil perfiles/brutos/ejemplo-perfil-bruto-plano.json --modelo savio-e3-9ed11dcc --salida-dir poc_slm/salidas/demo-e3
```

- `poc_slm/salidas/` esta en `.gitignore`. No usar `salidas/e3/base` ni `salidas/e3/ajustado` como `--salida-dir`: se sobrescribe evidencia.
- Para comparar sin Ollama: mostrar `salidas/e3/base/` (antes del ajuste) y `salidas/e3/ajustado/` (despues).
- Sin el modelo ajustado, quitar `--modelo`: corre con el base, que cumple el formato pero no interpreta bien los puntajes.

## Tests

Son scripts de Python y pruebas con `pytest` en `tests/`; no hay lint ni typecheck. Desde la raiz, con el entorno activo y `requirements.txt` instalado (codigo 0 = pasa):

| Comando | Cubre | Estado (2026-12-15) |
|---|---|---|
| `python poc_slm/test_interpretador.py` | Backend E3-07, importador GGUF y coincidencia con el notebook | OK, 50 chequeos |
| `python poc_slm/test_guardrail_etico.py` | Aviso y guardrail no clinico (E3-03) | OK, 10 chequeos |
| `python poc_slm/test_prompt_builder.py` | Prompt Builder semanal (E2-10) | OK, 12 chequeos |
| `python benchmarks/test_rubrica_e3.py` | Rubrica y auditoria de citas (E3-09), con `unittest` | OK, 22 pruebas |
| `python benchmarks/test_sintesis_e3.py` | Sintesis aislada, reauditoria y formulario de revision humana (E3-09), con `unittest` | OK, 42 pruebas |
| `python docs/especificaciones/test_validar_perfiles_brutos.py` | Contrato de puntajes brutos (E3-04) | OK, 17 chequeos |
| `python docs/especificaciones/test_validar_corpus_anonimizado.py` | Privacidad del corpus (E3-03) | OK, 15 chequeos |
| `python poc_slm/test_feedback_tracker.py` | Feedback, KPIs e importacion de Moodle con filas de prueba (E2-11) | OK, 10 chequeos |
| `python -m pytest tests/` | Validador de perfiles E2 (`tests/test_validar_perfiles.py`) e importacion de Moodle (`tests/test_importar_moodle.py`) | OK, 11 pruebas (2026-12-18) |

Ninguno necesita Ollama, Docker ni GPU. `.github/workflows/tests.yml` los ejecuta en cada PR, hacia cualquier rama, y en cada push a `master` y `dev/**`, con Python 3.11 y 3.12; todos bloquean. Corre en `ubuntu-latest` y el equipo trabaja en Windows: los tests deben pasar en ambos, sin rutas fijas como `C:/...`. **Un test nuevo se agrega a esta tabla y al workflow.**

Validadores de datos y docs (no son tests y no corren en CI):

```bash
python docs/validar-docs.py                             # enlaces y estructura; los avisos no cortan
python docs/especificaciones/validar-perfiles-brutos.py
python docs/especificaciones/validar-corpus-anonimizado.py --entrada datos/corpus/corpus.jsonl
python docs/especificaciones/validar-perfiles.py        # E2; 3/3 validos (ignora perfiles/brutos/ y estratos.json)
```

### Verificaciones manuales fuera de CI

No existe ningun `test_*.py` que requiera Ollama, Docker o GPU. Estas son las comprobaciones que si los necesitan:

| Comprobacion | Necesita | Por que queda fuera |
|---|---|---|
| `interpretador.py` sin `--dry-run` y `demo_local.py` (ademas, escritorio) | Ollama; GGUF para el ajustado | El GGUF (~1 GB) no esta en git y la salida varia (temperatura 0.2) |
| `recommender.py`, `prompt_builder.py` sin `--dry-run` y `prompts/pruebas-adversariales.md` | Ollama | Salida no determinista que se revisa leyendola |
| `benchmarks/evaluar_e3.py`, `probar_refuerzo_e3.py`, `probar_sintesis_e3.py` sin `--dry-run` | Ollama y GGUF | Minutos u horas de CPU; generan evidencia por equipo |
| `benchmarks/benchmark.py`, `e2_09_candidatos.py`, `e2_09_concurrencia.py` | Ollama; GPU NVIDIA en modo GPU | Miden el hardware: en un runner compartido la cifra no sirve |
| `entrenamiento/probar_notebook_local.py` | Ollama, llama.cpp, PyTorch y stack de entrenamiento | Entrena, convierte y cuantiza un modelo |
| `entrenamiento/ajuste_qlora_gguf.ipynb` y `notebook-e3-08-sft-qlora.ipynb` | GPU CUDA (Colab T4) | Los runners estandar no tienen GPU |
| `feedback_tracker.py importar-moodle`, `extraer_puntajes_brutos.py`, `generar-perfil.py`, `scripts/inventario_curso_moodle.py`, `scripts/extraer_curso_moodle.py` | Docker con Moodle | Leen una base local con datos que no se versionan, algunos reales |

Tambien queda fuera, por otro motivo, `skills/archify/test/`: es codigo de terceros copiado sin el resto de su repositorio, y cientos de sus pruebas fallan por archivos ausentes. Para esa skill basta con el `doctor`.

## Acoplamientos no obvios

- `benchmarks/benchmark.py` importa funciones de `poc_slm/recommender.py` via `sys.path.insert`; cambios en la interfaz de `recommender.py` rompen el benchmark.
- `recommender.py` carga el system prompt en runtime desde `prompts/system_guardrails.md`: **editar ese archivo cambia el comportamiento del modelo** (4 reglas de guardrails: solo temas de la materia, nunca soluciones completas, tono empatico, estructura Markdown fija).
- Topes de tokens distintos a proposito: recommender usa `num_predict=600`; benchmark fija 300 para comparacion justa. No unificarlos.
- `--refuerzo` (mitigacion V2): los SLMs 1.5B-2B ignoran el system prompt; el refuerzo repite las reglas en el prompt de usuario y es el modo de referencia de la demo. La regla 5 nombra dinamicamente el estilo del evento — con regla generica el modelo no adapta visual vs. textual. Detalles y alucinaciones conocidas: `prompts/README.md`.
- Todos los scripts corren desde la raiz del repo (rutas resueltas relativas a ella).
- `SYSTEM_E3` y `perfil_legible()` de `interpretador.py` deben coincidir con `notebook-e3-08-sft-qlora.ipynb`: el modelo se entreno con ese formato. Si cambia uno, cambia el otro (lo verifica `test_interpretador.py`) y hay que reentrenar.
- `docs/especificaciones/contrato_bruto.py` (rangos) y `poc_slm/guardrail_etico.py` (aviso) son codigo compartido por backend, validadores y corpus; tras tocarlos, correr todos los tests.
- `benchmarks/evaluar_e3.py` importa de `benchmark.py`, `rubrica_e3.py` e `interpretador.py`. `test_rubrica_e3.py` y `test_sintesis_e3.py` lo importan a su vez, por eso necesitan `psutil` y `requests`.
- `poc_slm/demo_local.py` reutiliza `interpretador.py` y `benchmarks/citas_json_e3.py`; ningun test la cubre. Si cambia la interfaz de esos modulos, abrir la demo.
- Inferencia E3 siempre en CPU: `num_gpu=0` va en el Modelfile y en cada solicitud. El interpretador usa `num_predict=1200` (tercer tope, tambien a proposito).
- El hash del corpus se calcula sobre bytes: si Git convierte LF a CRLF cambia el SHA-256 y `reauditar_e3.py` se detiene. No editar los hashes guardados.
- `python fichas/construir_fichas.py` descarga datos y reescribe `fichas_interpretativas.json` de inmediato; no tiene `--help`.

## Estructura y convenciones

- `poc_slm/` scripts de inferencia. E1: `recommender.py` + `eventos/<escenario>.json` (valores validos de `--escenario`). E2: `prompt_builder.py`, `feedback_tracker.py`, `recursos/`. E3: `interpretador.py`, `demo_local.py`, `importar_gguf.py`, `lectura_baremos.py`, `guardrail_etico.py`.
- `perfiles/` `brutos/` (3 ejemplos sinteticos para E3), `sinteticos/` (150 perfiles generados), `reales/` (solo local) y, en la raiz, ejemplos de E2 en escala 1.0-5.0.
- `datos/corpus/` corpus de entrenamiento E3-06 (150 registros sinteticos); `datos/curso/` reportes del corpus del curso del profesor, que es otro y no se mezcla.
- `fichas/` 121 fichas interpretativas con fuente; `scripts/` generacion del corpus E3-06 y extraccion del curso.
- `entrenamiento/` notebook de ajuste con Qwen 0.5B. El que produjo el modelo 1.5B ajustado es `docs/entregas/entrega-3-interpretacion-psicometrica/notebook-e3-08-sft-qlora.ipynb`.
- `salidas/e3/` salidas medidas del backend, base y ajustado.
- `modulos/` codigo de los bloques de Moodle (sus `.github/workflows/` no se ejecutan en este repo); `moodle/` Docker local; `fuentes/` documentos del docente, no versionados.
- `prompts/` guardrails, escenarios, pruebas adversariales y `salidas-respaldo/` (plan B pre-generado de la demo).
- `benchmarks/resultados/<equipo>/` — solo datos medidos por el equipo, separados por maquina; nuevas corridas van en la subcarpeta del equipo correspondiente.
- `docs/entregas/` organizacion por entregas/sprints con issues asociados; convenciones de flujo (1 issue en progreso por persona, revision por par) y formato de commits `tipo(alcance): descripcion (#issue)` en `docs/entregas/README.md`.
- `docs/especificaciones/` schemas JSON de perfil bruto/perfil/recurso/feedback, baremos, validadores y sus tests; `experimentos/bitacora.md` registro de pruebas de Entregas 2 y 3.
- `skills/archify/` skill de diagramas (arquitectura/workflow/sequence/dataflow/lifecycle) copiado al proyecto; se registra via `"skills": ["./skills"]` en `opencode.jsonc` (una carpeta `skills/` suelta NO es detectada por OpenCode sin esa config). Verificar con `node skills/archify/bin/archify.mjs doctor`. Requiere Node 18+.
- `skills/` tiene 11 skills en total; inventario, origen y reglas en `skills/README.md`. Propias de Entrega 3: `corpus-psicometrico`, `entrenamiento-qlora` y `ollama-runtime`. No editar las de terceros.
- Decision de modelos ya tomada (benchmarks): Qwen 2.5 1.5B para demo local sin GPU, Qwen 2.5 3B objetivo institucional (licencia pendiente de validar), Gemma 2 2B solo comparativo. Para Entrega 3: Qwen 2.5 1.5B ajustado (`savio-e3-9ed11dcc`, GGUF Q4_K_M).
