# Ensayo de sintesis aislada con hechos calculados

Modelo de sintesis: `qwen2.5:3b`. Condicion: `control_3b`.

Un solo perfil sintetico conocido, una respuesta sin reintentos. Calentamiento excluido de la latencia.
Python construye las tres secciones de datos. Solo la sintesis procede del SLM; el aviso procede del backend.
La conservacion de puntajes por Python no acredita fidelidad numerica del modelo.
El prompt y el limite de salida cambiaron; las latencias previas de perfiles completos no constituyen un control comparable.

| Medida | Resultado |
|---|---:|
| Latencia de la sintesis (s) | 22.04 |
| Tokens generados | 111 |
| Tokens/s | 10.63 |
| RAM pico RSS (GB decimal) | 2.225 |
| VRAM del modelo (bytes) | 0 |
| CPU verificada | True |
| Aceptacion automatica parcial del candidato | False |

## Hallazgos automaticos

- sintesis: no debe reclasificar numeros, bandas o polos; la lectura ya esta en las filas

## Archivos

- [Protocolo y hechos enviados](protocolo.json)
- [Respuesta cruda y mediciones](respuesta.json)
- [Sintesis original](sintesis-cruda.md)
- [Candidato con procedencia mixta](perfil-candidato.md)
