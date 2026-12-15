# Reauditoria parcial de sintesis ya medidas

Criterio revisado despues de observar los ensayos, aplicado por igual a todas las respuestas indicadas.
Solo permite el resumen negativo global de ILS si todos los ejes calculados son neutros.
La extension y los demas controles originales se mantienen sobre el texto original. Se agregan indicios de actividad/material y control de contextos clinicos.
Sin nuevas inferencias. Las cifras siguientes se copian de las mediciones originales.

| Modelo | Aceptacion original | Contenido parcial v2 | ASCII original | Sintesis (s) |
|---|---|---|---|---:|
| savio-e3-9ed11dcc | False | False | True | 12.40 |
| qwen2.5:1.5b | False | False | False | 12.03 |
| qwen2.5:3b | False | True | False | 22.04 |

## savio-e3-9ed11dcc

[Ensayo original](../e3-sintesis-20261116T231118Z/informe.md)

- sintesis: no debe reclasificar numeros, bandas o polos; la lectura ya esta en las filas
- sintesis: material no reconocido; requiere revision de la propuesta
- sintesis: incluye contexto clinico fuera de esta tarea de estudio

## qwen2.5:1.5b

[Ensayo original](../e3-sintesis-20261116T231547Z/informe.md)

- sintesis: se requieren una o dos frases breves, ademas del aviso
- sintesis: actividad no reconocida; requiere revision de la propuesta

## qwen2.5:3b

[Ensayo original](../e3-sintesis-20261116T235326Z/informe.md)

Sin hallazgos en los controles parciales v2. Revision integral pendiente.

[Candidato derivado para revisar](candidato-03.md)
La sintesis solo pierde tildes; las secciones factuales y el aviso los construye Python. La respuesta cruda se conserva.

Los resultados originales no se cambian. No se acredita la meta global ni se activa el candidato en el backend.
La normalizacion de estilo no es una nueva generacion ni una mejora aprendida por el modelo.

[Auditoria y hashes](auditoria.json)
