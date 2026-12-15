# Ensayo de sintesis aislada con hechos calculados

Un solo perfil sintetico conocido, una respuesta sin reintentos. Calentamiento excluido de la latencia.
Python construye las tres secciones de datos. Solo la sintesis procede del SLM; el aviso procede del backend.
La conservacion de puntajes por Python no acredita fidelidad numerica del modelo.
El prompt y el limite de salida cambiaron; las latencias previas de perfiles completos no constituyen un control comparable.

| Medida | Resultado |
|---|---:|
| Latencia de la sintesis (s) | 12.40 |
| Tokens generados | 73 |
| Tokens/s | 16.64 |
| RAM pico RSS (GB decimal) | 1.186 |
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
