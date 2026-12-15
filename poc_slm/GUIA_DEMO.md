# Demo grafica local del modelo ajustado

Desde la raiz del repositorio, con Ollama abierto:

```powershell
python poc_slm/demo_local.py
```

La ventana usa Tkinter, incluido en la instalacion habitual de Python para
Windows. Reutiliza `requests`, la inferencia del interpretador y la auditoria
existentes. El modelo seleccionado por defecto es `savio-e3-9ed11dcc`; no se
sustituye por un modelo base si falta. La inferencia solicita CPU con
`num_gpu=0`, igual que el backend. La demo no descarga modelos ni escribe
respuestas o mediciones.

## Guion de presentacion

1. Explica: "Tenemos un prototipo local ejecutable y un modelo ajustado que
   genera interpretaciones. La evaluacion encontro errores en bandas y
   preferencias, por lo que su calidad interpretativa sigue en validacion."
2. Selecciona Dominante. Muestra Puntajes y Totales CHASIDE: son datos sinteticos
   de entrada, no resultados calculados por el modelo.
3. Pulsa Generar en vivo. Espera a que aparezca la respuesta y muestra su modelo,
   tiempo, tokens y fecha UTC. Una prueba anterior en este equipo tardo unos
   30 segundos; la duracion puede variar.
4. Lee las cuatro secciones. El texto del SLM se muestra sin corregir puntajes,
   bandas ni conclusiones. El aviso al pie de la ventana procede de la interfaz.
5. Abre Auditoria parcial para mostrar omisiones, contradicciones reconocidas y
   puntos que el detector no pudo evaluar. El control basico del backend puede
   no detectar errores que si aparecen en la auditoria. Ninguno sustituye la
   revision humana.
6. Abre Lectura por reglas para comparar con la referencia calculada por Python.
   Esa referencia no se inserta en la respuesta ni se atribuye al SLM.

El modelo tambien puede afirmar que un profesional o psicologo reviso el texto.
Esas frases son contenido generado sin evidencia de esa revision. El detector
parcial no reconoce todas sus variantes; no las presentes como una revision real.

Puedes repetir con Brecha de interes y aptitud o Plano. Los nombres identifican
fixtures del proyecto; no son diagnosticos.

## Respaldo identificado

Ver respuesta guardada lee el JSON existente de `salidas/e3/ajustado/` para el
perfil seleccionado. La ventana lo identifica como GUARDADA y muestra la fecha,
modelo y metricas originales; la auditoria se recalcula sobre el texto guardado.
Estos archivos incluyen postproceso del backend. No es una nueva inferencia ni
una aprobacion de su contenido. La demo no modifica esos archivos.

## Alternativa por consola

```powershell
python poc_slm/interpretador.py --perfil perfiles/brutos/ejemplo-perfil-bruto-dominante.json --modelo savio-e3-9ed11dcc
```

En la consola, `Validacion: OK` acredita solo el control automatico basico.
La calidad integral de la interpretacion sigue pendiente de revision.
