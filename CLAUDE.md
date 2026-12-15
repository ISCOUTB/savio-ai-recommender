# CLAUDE.md

Las instrucciones del proyecto estan en AGENTS.md (reglas, comandos, tests, estructura). Si algo cambia, se edita alli y no aqui.

@AGENTS.md

## Skills del proyecto

Viven en `skills/`, registradas para OpenCode. Claude Code no las detecta en esa ruta: cuando la tarea coincida, leer `skills/<nombre>/SKILL.md` antes de empezar.

| Tarea | Skill |
|---|---|
| Corpus de E3-06: generar, validar, dividir | `corpus-psicometrico` |
| Ajuste del SLM y conversion a GGUF (E3-08) | `entrenamiento-qlora`, `trl-training` |
| Ollama: modelos, latencia, diagnostico | `ollama-runtime` |
| Elegir o servir modelos GGUF en CPU | `huggingface-local-models` |
| Diagramas | `archify` |
| Prompts y guardrails | `prompt-engineering-patterns` |
| Moodle y Docker | `moodle-external-api-development`, `docker-patterns` |
| Revision de cambios grandes | `adversarial-review` |
| Organizar codigo Python | `python-project-structure` |

Si una skill contradice a AGENTS.md, manda AGENTS.md. Inventario y licencias: [skills/README.md](skills/README.md).
