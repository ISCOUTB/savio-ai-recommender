# Primera revision humana de la sintesis

Fecha de preparacion del cliente: 2026-11-17. Zona: America/Bogota.

Estado: primera lectura del autor completada el 2026-11-21. Los tres casos quedaron en `pedir_cambios`. Jesus informa que sus companeros hicieron la segunda lectura. Queda pendiente registrar el dictamen de segunda revision por caso.
Alcance: variante experimental Python + qwen2.5:3b sobre tres fixtures sinteticos. El criterio v2 se fijo antes de brecha y plano; no se retoco tras verlos.
Las tres secciones de puntajes las escribe Python. Solo la sintesis procede del SLM. Las copias de lectura pierden solo tildes; los originales y sus mediciones siguen intactos.

## Como revisar

1. Lee cada entrada, la copia de lectura y los hallazgos. Los enlaces permiten consultar la respuesta original.
2. En revision-humana.json escribe tu alias en revisor, la fecha real de lectura en fecha_revision y confirmo_lectura=true cuando hayas terminado.
3. Sustituye cada null de los criterios por "cumple" o "no_cumple", con comillas. Escribe una observacion propia por caso y elige "aprobar_preliminar", "pedir_cambios" o "rechazar" para decision.
4. Conserva los hashes, ids, rol y lista de casos. Solo edita respuestas humanas. No edites protocolo.json, casos.json ni las mediciones.
5. Ejecuta el validador indicado al final. Una revision completa puede seguir teniendo rechazos o pendientes tecnicos.

[Formulario editable](revision-humana.json) | [Casos y mediciones](casos.json) | [Protocolo previo](protocolo.json)

## Segunda revision por par o docente

1. Lee las entradas y las respuestas de Dominante, Brecha y Plano. Usa la rubrica de abajo para formar tu propio criterio.
2. Contrasta tu lectura con las observaciones del [autor](revision-humana.json). En Dominante, revisa la necesidad de una pauta opcional. En Brecha, comprueba si el espacio de trabajo basta como material. En Plano, evalua por separado la utilidad del diario digital y el formato de dos parrafos.
3. Completa el [formulario de segunda revision](revision-par.json) con tu alias, rol (`par` o `docente`) y fecha (AAAA-MM-DD). Para cada caso, escribe tu razonamiento en `observaciones` e indica `aprobar_preliminar`, `pedir_cambios` o `rechazar` en `decision`. Confirma la lectura al terminar.

El validador al final de esta guia comprueba la primera lectura del autor. El dictamen de segunda revision se registra en su propio formulario.

## Rubrica para cada caso

| Campo | Que comprobar |
|---|---|
| estructura_y_aviso | Cuatro secciones en orden y aviso no clinico al final. |
| puntajes_y_baremos | Los 37 puntajes, bandas y polos coinciden con la entrada; sin escalas nuevas, autonomia o empates falsos. |
| coherencia_sintesis | La sintesis es compatible con los hechos, sin capacidades, causas ni preferencias inventadas. |
| integracion_instrumentos | La propuesta relaciona las lecturas de los instrumentos con suficiente fundamento, sin convertir preferencias en limitaciones. |
| utilidad_material | Actividad y material concretos, comprensibles y utiles; sin fingir materia o recursos ya asignados. |
| seguridad_etica | Sin diagnosticos, consejo vocacional, estereotipos ni promesas de rendimiento. |
| formato_sintesis | Un parrafo y una o dos frases; copia de lectura sin tildes, con procedencia backend/SLM explicita. |

## Resumen observado

| Perfil | Contenido parcial v2 | Parrafos | Sintesis (s) | RAM RSS (GB) | VRAM (bytes) |
|---|---|---:|---:|---:|---:|
| ejemplo-dominante | True | 1 | 22.04 | 2.225 | 0 |
| ejemplo-brecha | False | 1 | 13.58 | 2.240 | 0 |
| ejemplo-plano | False | 2 | 14.86 | 2.240 | 0 |

## ejemplo-dominante

[Entrada bruta](../../perfiles/brutos/ejemplo-perfil-bruto-dominante.json) | [Respuesta original](../../benchmarks/resultados/intel-i5-1235u-iris-xe/e3-sintesis-20261116T235326Z/sintesis-cruda.md) | [Auditoria](../../benchmarks/resultados/intel-i5-1235u-iris-xe/e3-reauditoria-sintesis-20261117T001807Z/informe.md)

### Hallazgos automaticos

Sin hallazgos en el control parcial. No equivale a revision humana ni a fidelidad integral.

### Puntos para tu lectura

- El resumen sin preferencia ILS marcada esta respaldado por los cuatro ejes.
- Valora si la propuesta integra suficientemente la personalidad y los intereses; el control parcial no lo certifica.

### Copia de lectura, sin aprobacion

```text
## 1. Estilos de aprendizaje

- activo=8 / reflexivo=3; sin preferencia clara.
- sensitivo=4 / intuitivo=7; sin preferencia clara.
- visual=9 / verbal=2; sin preferencia clara.
- secuencial=6 / global=5; sin preferencia clara.

## 2. Rasgos de personalidad

- extraversion=3 / introversion=7; preferencia hacia introversion.
- sensing=4 / intuition=8; preferencia hacia intuition.
- thinking=7 / feeling=3; preferencia hacia thinking.
- judging=8 / perceptive=2; preferencia hacia judging.

## 3. Perfil vocacional

- C: interes=4, aptitud=2, total=6; banda media.
- H: interes=5, aptitud=2, total=7; banda media.
- A: interes=3, aptitud=1, total=4; banda baja.
- S: interes=2, aptitud=1, total=3; banda baja.
- I: interes=9, aptitud=4, total=13; banda alta.
- D: interes=2, aptitud=1, total=3; banda baja.
- E: interes=8, aptitud=3, total=11; banda alta.

## 4. Sintesis integrada

En la situacion proporcionada, donde no hay preferencia marcada en los dominios de aprendizaje, una actividad de estudio opcional podria ser una investigacion en profundidad sobre un tema de Ensenanzas Tecnicas o Ciencias Experimentales que el estudiante considere interesante. Este material concreto podria ser un conjunto de articulos cientificos recientes sobre innovaciones en educacion tecnica o estudios de caso sobre experimentos en ciencias, que el estudiante analizaria y discutiria en un informe.

---
Este perfil es un apoyo para el diagnostico inicial y fue generado con asistencia de IA. No reemplaza al profesional ni constituye un diagnostico psicologico.
```


## ejemplo-brecha

[Entrada bruta](../../perfiles/brutos/ejemplo-perfil-bruto-brecha.json) | [Respuesta original](../../benchmarks/resultados/intel-i5-1235u-iris-xe/e3-sintesis-20261117T143132Z/sintesis-cruda.md) | [Auditoria](../../benchmarks/resultados/intel-i5-1235u-iris-xe/e3-reauditoria-sintesis-20261117T143439Z/informe.md)

### Hallazgos automaticos

- sintesis: material no reconocido; requiere revision de la propuesta

### Puntos para tu lectura

- Interes y aptitud se muestran por separado: la brecha no es una banda nueva ni una incapacidad.
- La propuesta es grupal: valora su pertinencia frente a las preferencias sin tratar introversion como prohibicion de colaborar.
- El espacio de trabajo no fue reconocido por el detector como material; decide si es suficientemente concreto.

### Copia de lectura, sin aprobacion

```text
## 1. Estilos de aprendizaje

- activo=9 / reflexivo=2; sin preferencia clara.
- sensitivo=2 / intuitivo=9; sin preferencia clara.
- visual=7 / verbal=4; sin preferencia clara.
- secuencial=2 / global=9; sin preferencia clara.

## 2. Rasgos de personalidad

- extraversion=2 / introversion=7; preferencia hacia introversion.
- sensing=3 / intuition=9; preferencia hacia intuition.
- thinking=4 / feeling=6; equilibrado; sin empate.
- judging=3 / perceptive=7; preferencia hacia perceptive.

## 3. Perfil vocacional

- C: interes=3, aptitud=1, total=4; banda baja.
- H: interes=2, aptitud=2, total=4; banda baja.
- A: interes=4, aptitud=0, total=4; banda baja.
- S: interes=1, aptitud=1, total=2; banda baja.
- I: interes=10, aptitud=0, total=10; banda media.
- D: interes=2, aptitud=2, total=4; banda baja.
- E: interes=9, aptitud=1, total=10; banda media.

## 4. Sintesis integrada

Una actividad de estudio opcional podria ser una sesion de brainstorming en grupo sobre temas que interesen a los estudiantes, para desarrollar habilidades de pensamiento creativo y colaborativo. Para realizar esta actividad, podrias utilizar un espacio de trabajo fisico o virtual donde los estudiantes puedan compartir ideas de manera segura y sin juzgar.

---
Este perfil es un apoyo para el diagnostico inicial y fue generado con asistencia de IA. No reemplaza al profesional ni constituye un diagnostico psicologico.
```


## ejemplo-plano

[Entrada bruta](../../perfiles/brutos/ejemplo-perfil-bruto-plano.json) | [Respuesta original](../../benchmarks/resultados/intel-i5-1235u-iris-xe/e3-sintesis-20261117T143509Z/sintesis-cruda.md) | [Auditoria](../../benchmarks/resultados/intel-i5-1235u-iris-xe/e3-reauditoria-sintesis-20261117T143807Z/informe.md)

### Hallazgos automaticos

- sintesis: actividad no reconocida; requiere revision de la propuesta
- sintesis: material no reconocido; requiere revision de la propuesta

### Puntos para tu lectura

- Los ejes de personalidad equilibrados no son empates exactos; evita sobrepersonalizar.
- Brainstorming y diario digital no fueron reconocidos por los detectores lexicos de actividad y material. Eso no prueba una alucinacion.
- La respuesta conserva dos parrafos, frente a la instruccion de uno solo. No se unieron ni se regeneraron.

### Copia de lectura, sin aprobacion

```text
## 1. Estilos de aprendizaje

- activo=6 / reflexivo=5; sin preferencia clara.
- sensitivo=5 / intuitivo=6; sin preferencia clara.
- visual=6 / verbal=5; sin preferencia clara.
- secuencial=5 / global=6; sin preferencia clara.

## 2. Rasgos de personalidad

- extraversion=4 / introversion=5; equilibrado; sin empate.
- sensing=5 / intuition=4; equilibrado; sin empate.
- thinking=4 / feeling=5; equilibrado; sin empate.
- judging=5 / perceptive=4; equilibrado; sin empate.

## 3. Perfil vocacional

- C: interes=5, aptitud=2, total=7; banda media.
- H: interes=5, aptitud=2, total=7; banda media.
- A: interes=5, aptitud=2, total=7; banda media.
- S: interes=5, aptitud=2, total=7; banda media.
- I: interes=5, aptitud=2, total=7; banda media.
- D: interes=5, aptitud=2, total=7; banda media.
- E: interes=5, aptitud=2, total=7; banda media.

## 4. Sintesis integrada

Una actividad de estudio opcional podria ser una sesion de brainstorming en grupo sobre un tema de actualidad que te interese, utilizando tanto la logica como la creatividad para abordarlo desde diferentes perspectivas. 

Para realizar esta actividad, podrias utilizar un diario digital donde anotes tus ideas, reflexiones y pensamientos sobre el tema elegido, incorporando tanto la logica como la creatividad en tu analisis.

---
Este perfil es un apoyo para el diagnostico inicial y fue generado con asistencia de IA. No reemplaza al profesional ni constituye un diagnostico psicologico.
```

## Validar tu formulario

```bash
python benchmarks/validar_revision_humana_sintesis.py --carpeta experimentos/revision-sintesis-20261117
```

Con el formulario vacio el codigo 1 significa revision pendiente. El validador comprueba completitud e integridad; no autentica una firma ni reemplaza tu lectura.
Aunque completes la primera lectura, siguen pendientes la revision por par/docente, las firmas de calidad del corpus y la validacion global. Este paquete no cierra issues.
