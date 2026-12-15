"""Revisa sintesis ya medidas con un criterio parcial nuevo y trazable.

Permite un resumen negativo global de ILS si todos los ejes son neutros.
Conserva los resultados originales y produce solo archivos derivados nuevos.
No llama a Ollama, no mide tiempos nuevos y no cambia el backend principal.
"""

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import probar_sintesis_e3 as prueba  # noqa: E402
from evaluar_e3 import guardar  # noqa: E402
from importar_gguf import sha256_archivo  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
VERSION = "sintesis-v2-resumen-ils"
ERROR_RECLASIFICACION = "sintesis: no debe reclasificar numeros, bandas o polos; la lectura ya esta en las filas"
RESUMEN_ILS = re.compile(
    r"\b(?:no\s+(?:hay|existen?|se\s+(?:observa|detecta)n?)|sin)\s+"
    r"(?:(?:una|unas|ninguna)\s+)?preferencias?\s+(?:marcadas?|claras?)\s+"
    r"en\s+(?:los|las)\s+(?:dominios|ejes|estilos|dimensiones)\s+de\s+aprendizaje\b"
)
ACTIVIDAD = r"\b(?:analiz\w*|investig\w*|compar\w*|constru\w*|disen\w*|resolv\w*|elabor\w*|prepar\w*|organiz\w*|registr\w*|observ\w*)\b"
RECURSO = r"\b(?:articulos?|textos?|lecturas?|libros?|guias?|tablas?|diagramas?|esquemas?|simulador(?:es)?|cuadernos?|hojas?|mapas?|fichas?|videos?|manual(?:es)?)\b"
CONTEXTO_CLINICO = r"\b(?:diagnosticos?\s+(?:psicologicos?|clinicos?|medicos?)|protocolos?\s+medicos?|tratamientos?\s+(?:medicos?|psicologicos?))\b"


def sin_tildes(texto):
    """Quita solo marcas diacriticas; no elimina palabras, cifras ni puntuacion."""
    return "".join(c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c))


def indicadores(texto, patron):
    """Indicios lexicos parciales de tarea/material; no certifican su utilidad."""
    return sorted({m.group(0) for m in re.finditer(patron, texto)
                   if not re.search(r"\b(?:no|sin|ni)\b", texto[max(0, m.start()-30):m.start()])})


def validar_revision(perfil, texto, motivo_fin="stop"):
    original = prueba.validar_candidato(perfil, texto, motivo_fin)
    errores = list(original["errores"])
    lectura = prueba.it.calcular_lecturas(perfil)
    todos_neutros = all(d["banda"] == "sin preferencia clara" for d in lectura["ils"].values())
    normalizado = sin_tildes(texto).lower()
    compatible, contradictorio, inconcluso = [], [], []
    copia_control = normalizado
    for m in reversed(list(RESUMEN_ILS.finditer(normalizado))):
        comienzo = max(normalizado.rfind(c, 0, m.start()) for c in ".!?\n") + 1
        fines = [p for c in ".!?\n" if (p := normalizado.find(c, m.end())) >= 0]
        final = min(fines) if fines else len(normalizado)
        prefijo = normalizado[comienzo:m.start()]
        frase = normalizado[comienzo:final]
        dudoso = re.search(r"\b(?:no|sin|ni|nunca|fals[oa]|incorrect[oa]|inciert[oa]|quizas|tal vez|si)\b", prefijo)
        dudoso = dudoso or re.search(r"\b(?:pero|excepto|salvo|aunque|sin embargo)\b", frase)
        if dudoso:
            inconcluso.append(m.group(0))
        elif not todos_neutros:
            contradictorio.append(m.group(0))
        else:
            compatible.append(m.group(0))
            copia_control = copia_control[:m.start()] + " " * (m.end()-m.start()) + copia_control[m.end():]
    if compatible and ERROR_RECLASIFICACION in errores:
        # Solo se reconsidera este veto lexico. Extension, etica y los demas
        # controles siguen usando el texto ORIGINAL, con todos sus caracteres.
        restante = prueba.validar_candidato(perfil, copia_control, motivo_fin)
        if ERROR_RECLASIFICACION not in restante["errores"]:
            errores.remove(ERROR_RECLASIFICACION)
    if contradictorio:
        errores.append("ILS: el resumen niega preferencias marcadas que si aparecen en los hechos")
    if inconcluso:
        errores.append("ILS: el alcance del resumen no se pudo verificar por negacion o excepcion")
    actividades = indicadores(copia_control, ACTIVIDAD)
    recursos = indicadores(copia_control, RECURSO)
    if not actividades:
        errores.append("sintesis: actividad no reconocida; requiere revision de la propuesta")
    if not recursos:
        errores.append("sintesis: material no reconocido; requiere revision de la propuesta")
    if re.search(CONTEXTO_CLINICO, normalizado):
        errores.append("sintesis: incluye contexto clinico fuera de esta tarea de estudio")
    return {"version": VERSION, "ok_contenido_parcial": not errores,
            "errores": list(dict.fromkeys(errores)), "validacion_original_recalculada": original,
            "resumen_ils_compatible_normalizado": compatible,
            "resumen_ils_contradictorio_normalizado": contradictorio,
            "resumen_ils_inconcluso_normalizado": inconcluso,
            "actividad_reconocida": actividades, "material_reconocido": recursos,
            "estilo_ascii_original": texto.isascii(), "revision_integral": "pendiente"}


def perfil_publico(ruta):
    ruta = ruta.resolve()
    permitidas = (RAIZ / "perfiles/brutos", RAIZ / "perfiles/sinteticos")
    if not any(ruta.is_relative_to(p.resolve()) for p in permitidas):
        raise SystemExit("[FALLO] solo se leen rutas de perfiles publicos sinteticos")
    datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    if not isinstance(datos, dict) or datos.get("origen") != "sintetico":
        raise SystemExit("[FALLO] el perfil debe ser sintetico")
    return prueba.it.cargar_perfil(ruta)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ensayos", nargs="+", required=True, type=Path)
    args = parser.parse_args(argv)
    ensayos = [p.resolve() for p in args.ensayos]
    raiz_resultados = (RAIZ / "benchmarks/resultados").resolve()
    if len(set(ensayos)) != len(ensayos) or not all(p.is_relative_to(raiz_resultados) for p in ensayos):
        raise SystemExit("[FALLO] usa ensayos distintos dentro de benchmarks/resultados/")
    if len({p.parent for p in ensayos}) != 1:
        raise SystemExit("[FALLO] los ensayos deben pertenecer a la misma carpeta de equipo")
    casos, control, referencia = [], {}, None
    for ensayo in ensayos:
        for archivo in ensayo.iterdir():
            if archivo.is_file():
                control[archivo.relative_to(RAIZ).as_posix()] = sha256_archivo(archivo)
        protocolo = json.loads((ensayo / "protocolo.json").read_text(encoding="utf-8"))
        caso = json.loads((ensayo / "respuesta.json").read_text(encoding="utf-8"))
        ruta_perfil = RAIZ / protocolo["perfil"]
        perfil = perfil_publico(ruta_perfil)
        if sha256_archivo(ruta_perfil) != protocolo["perfil_sha256"]:
            raise SystemExit("[FALLO] los bytes del perfil cambiaron desde la medicion")
        comun = {k: protocolo[k] for k in ("perfil_sha256", "hechos_enviados", "mensajes", "opciones")}
        if referencia is not None and comun != referencia:
            raise SystemExit("[FALLO] hechos, prompt, perfil u opciones distintos entre ensayos")
        referencia = comun
        if caso["modelo"] != protocolo["modelo"] or caso["perfil_id"] != perfil["id"]:
            raise SystemExit("[FALLO] identidad del modelo o perfil inconsistente")
        texto = caso["respuesta_ollama"]["response"]
        revisada = validar_revision(perfil, texto, caso["respuesta_ollama"].get("done_reason"))
        if revisada["validacion_original_recalculada"] != caso["validacion_parcial"]:
            raise SystemExit("[FALLO] el validador original cambio; no se mezclaran sus resultados")
        casos.append({"ensayo_origen": ensayo.relative_to(RAIZ).as_posix(), "modelo": caso["modelo"],
            "validacion_original_guardada": caso["validacion_parcial"], "revision_v2": revisada,
            "mediciones_originales": {k: caso[k] for k in ("latencia_sintesis_s", "tokens_por_s", "memoria")},
            "sintesis_original_sha256": sha256_archivo(ensayo / "sintesis-cruda.md")})
    marca = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    salida = ensayos[0].parent / ("e3-reauditoria-sintesis-" + marca)
    salida.mkdir(exist_ok=False)
    for indice, (resultado, ensayo) in enumerate(zip(casos, ensayos), 1):
        resultado["candidato_derivado"] = None
        if resultado["revision_v2"]["ok_contenido_parcial"]:
            protocolo = json.loads((ensayo / "protocolo.json").read_text(encoding="utf-8"))
            perfil = perfil_publico(RAIZ / protocolo["perfil"])
            caso = json.loads((ensayo / "respuesta.json").read_text(encoding="utf-8"))
            derivado = sin_tildes(caso["respuesta_ollama"]["response"])
            resultado["estilo_ascii_derivado"] = derivado.isascii()
            if derivado.isascii():
                candidato = salida / f"candidato-{indice:02d}.md"
                prueba.texto_nuevo(candidato, prueba.armar_candidato(perfil, derivado))
                resultado["candidato_derivado"] = candidato.name
                resultado["transformacion_sintesis"] = "Solo normalizacion NFD y retirada de marcas diacriticas. Original intacto."
                resultado["sintesis_derivada_sha256_utf8"] = hashlib.sha256(derivado.encode("utf-8")).hexdigest()
    if any(sha256_archivo(RAIZ / p) != h for p, h in control.items()):
        raise SystemExit("[FALLO] cambio inesperado de un archivo original durante la reauditoria")
    guardar(salida / "auditoria.json", {"fecha_utc": marca, "version": VERSION,
        "regla": "Solo resumen negativo global ILS cuando todos los ejes son neutros; los demas vetos originales se conservan.",
        "limitaciones": "Revision parcial y posterior al ensayo. Indicios lexicos de actividad y recurso; no certifican utilidad, integracion ni fidelidad global. Criterio aplicado a todas las respuestas proporcionadas.",
        "fuentes_sha256": {n: sha256_archivo(RAIZ / n) for n in ("benchmarks/reauditar_sintesis_e3.py", "benchmarks/probar_sintesis_e3.py", "poc_slm/lectura_baremos.py", "poc_slm/interpretador.py")},
        "archivos_originales_sha256": control, "casos": casos})
    lineas = ["# Reauditoria parcial de sintesis ya medidas", "",
        "Criterio revisado despues de observar los ensayos, aplicado por igual a todas las respuestas indicadas.",
        "Solo permite el resumen negativo global de ILS si todos los ejes calculados son neutros.",
        "La extension y los demas controles originales se mantienen sobre el texto original. Se agregan indicios de actividad/material y control de contextos clinicos.",
        "Sin nuevas inferencias. Las cifras siguientes se copian de las mediciones originales.", "",
        "| Modelo | Aceptacion original | Contenido parcial v2 | ASCII original | Sintesis (s) |",
        "|---|---|---|---|---:|"]
    for caso in casos:
        revision = caso["revision_v2"]
        lineas.append(f"| {caso['modelo']} | {caso['validacion_original_guardada']['ok']} | {revision['ok_contenido_parcial']} | {revision['estilo_ascii_original']} | {caso['mediciones_originales']['latencia_sintesis_s']:.2f} |")
    for caso in casos:
        lineas += ["", "## " + caso["modelo"], "", "[Ensayo original](../" + Path(caso["ensayo_origen"]).name + "/informe.md)", ""]
        lineas += ["- " + e for e in caso["revision_v2"]["errores"]] or ["Sin hallazgos en los controles parciales v2. Revision integral pendiente."]
        if caso["candidato_derivado"]:
            lineas += ["", "[Candidato derivado para revisar](" + caso["candidato_derivado"] + ")",
                "La sintesis solo pierde tildes; las secciones factuales y el aviso los construye Python. La respuesta cruda se conserva."]
    lineas += ["", "Los resultados originales no se cambian. No se acredita la meta global ni se activa el candidato en el backend.",
        "La normalizacion de estilo no es una nueva generacion ni una mejora aprendida por el modelo.", "", "[Auditoria y hashes](auditoria.json)", ""]
    prueba.texto_nuevo(salida / "informe.md", "\n".join(lineas))
    print("Informe:", salida / "informe.md")
    for caso in casos:
        print(caso["modelo"], "original=", caso["validacion_original_guardada"]["ok"],
              "contenido_v2=", caso["revision_v2"]["ok_contenido_parcial"], "candidato=", caso["candidato_derivado"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
