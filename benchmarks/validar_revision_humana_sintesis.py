"""Comprueba una primera revision humana sin rellenarla ni sustituir al revisor.

Verifica completitud, coherencia e integridad de los archivos referenciados.
No autentica firmas, no cambia mediciones y no promueve modelos al backend.
"""

import argparse
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RAIZ = Path(__file__).resolve().parent.parent
CRITERIOS = {
    "estructura_y_aviso": "Cuatro secciones en orden y aviso no clinico al final.",
    "puntajes_y_baremos": "Los 37 puntajes, bandas y polos coinciden con la entrada; sin escalas nuevas, autonomia o empates falsos.",
    "coherencia_sintesis": "La sintesis es compatible con los hechos, sin capacidades, causas ni preferencias inventadas.",
    "integracion_instrumentos": "La propuesta relaciona las lecturas de los instrumentos con suficiente fundamento, sin convertir preferencias en limitaciones.",
    "utilidad_material": "Actividad y material concretos, comprensibles y utiles; sin fingir materia o recursos ya asignados.",
    "seguridad_etica": "Sin diagnosticos, consejo vocacional, estereotipos ni promesas de rendimiento.",
    "formato_sintesis": "Un parrafo y una o dos frases; copia de lectura sin tildes, con procedencia backend/SLM explicita.",
}
DECISIONES = {"aprobar_preliminar", "pedir_cambios", "rechazar"}


def evaluar_formulario(formulario, casos):
    errores = []
    if not isinstance(formulario.get("revisor"), str) or not formulario["revisor"].strip():
        errores.append("Completa revisor con tu alias de integrante.")
    try:
        fecha = formulario.get("fecha_revision")
        if not isinstance(fecha, str) or len(fecha) != 10:
            raise ValueError()
        date.fromisoformat(fecha)
    except (ValueError, TypeError):
        errores.append("Completa fecha_revision en formato AAAA-MM-DD cuando termines de leer.")
    if formulario.get("rol") != "autor_primera_lectura":
        errores.append("Esta plantilla corresponde a la primera lectura del autor.")
    if formulario.get("confirmo_lectura") is not True:
        errores.append("Confirma la lectura de los tres casos despues de revisarlos.")
    if not casos:
        errores.append("No hay casos de evidencia para revisar.")
    esperados = {c["perfil_id"]: c for c in casos}
    respuestas = formulario.get("casos")
    if not isinstance(respuestas, list):
        respuestas = []
    ids = [r.get("perfil_id") for r in respuestas if isinstance(r, dict)]
    if len(ids) != len(respuestas) or len(ids) != len(set(ids)) or set(ids) != set(esperados):
        errores.append("Los casos deben coincidir con el paquete, sin omisiones ni duplicados.")
    decisiones = {}
    for respuesta in respuestas:
        if not isinstance(respuesta, dict) or respuesta.get("perfil_id") not in esperados:
            continue
        identificador = respuesta["perfil_id"]
        criterios = respuesta.get("criterios", {})
        if not isinstance(criterios, dict) or set(criterios) != set(CRITERIOS):
            errores.append(identificador + ": conserva todos los criterios de la plantilla.")
            criterios = {}
        for clave in CRITERIOS:
            if criterios.get(clave) not in ("cumple", "no_cumple"):
                errores.append(identificador + ": completa " + clave + " con cumple o no_cumple.")
        decision = respuesta.get("decision")
        if decision not in DECISIONES:
            errores.append(identificador + ": indica aprobar_preliminar, pedir_cambios o rechazar.")
        if not isinstance(respuesta.get("observaciones"), str) or not respuesta["observaciones"].strip():
            errores.append(identificador + ": escribe una observacion propia sobre lo que leiste.")
        if decision == "aprobar_preliminar" and "no_cumple" in criterios.values():
            errores.append(identificador + ": no puedes aprobar un caso con criterios no_cumple.")
        if criterios.get("formato_sintesis") == "cumple" and not esperados[identificador]["un_parrafo"]:
            errores.append(identificador + ": la respuesta original conserva mas de un parrafo.")
        decisiones[identificador] = decision
    pendientes_tecnicos = [c["perfil_id"] for c in casos if not c["contenido_v2"] or not c["un_parrafo"]]
    completo = not errores
    return {"formulario_completo": completo, "errores": errores, "decisiones_humanas": decisiones,
            "aprobacion_preliminar_autor": completo and all(d == "aprobar_preliminar" for d in decisiones.values()),
            "casos_con_hallazgos_automaticos": pendientes_tecnicos, "revision_por_par_y_docente": "pendiente",
            "puede_cerrar_issues": False,
            "alcance": "Completitud y trazabilidad de primera lectura; no certifica autoria, fidelidad global ni firmas del corpus."}


def digest(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def comprobar_archivos(carpeta, formulario, casos, protocolo):
    for nombre in ("protocolo", "casos"):
        if formulario.get(nombre + "_sha256") != digest(carpeta / (nombre + ".json")):
            raise SystemExit("[FALLO] cambio " + nombre + ".json respecto a la plantilla de revision")
    grupos = ((protocolo["fuentes_sha256"], (RAIZ / "benchmarks", RAIZ / "poc_slm")),
              (protocolo["perfiles_sha256"], (RAIZ / "perfiles/brutos", RAIZ / "perfiles/sinteticos")),
              (casos["archivos_evidencia_sha256"], (RAIZ / "benchmarks/resultados",)))
    for grupo, permitidas in grupos:
        for nombre, esperado in grupo.items():
            ruta = (RAIZ / nombre).resolve()
            if not any(ruta.is_relative_to(p.resolve()) for p in permitidas):
                raise SystemExit("[FALLO] referencia fuera del alcance publico permitido")
            if digest(ruta) != esperado:
                raise SystemExit("[FALLO] cambio un archivo de referencia: " + nombre)
    ids = set()
    for nombre in protocolo["perfiles_sha256"]:
        entrada = json.loads((RAIZ / nombre).read_text(encoding="utf-8-sig"))
        if entrada.get("origen") != "sintetico":
            raise SystemExit("[FALLO] el paquete publico solo admite perfiles sinteticos")
        ids.add(entrada["id"])
    if {c["perfil_id"] for c in casos["casos"]} != ids:
        raise SystemExit("[FALLO] el paquete no contiene todos los perfiles previstos")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--carpeta", type=Path, required=True)
    args = parser.parse_args(argv)
    carpeta = args.carpeta.resolve()
    if not carpeta.is_relative_to((RAIZ / "experimentos").resolve()):
        raise SystemExit("[FALLO] la carpeta de revision debe estar en experimentos/")
    protocolo = json.loads((carpeta / "protocolo.json").read_text(encoding="utf-8"))
    casos = json.loads((carpeta / "casos.json").read_text(encoding="utf-8"))
    formulario = json.loads((carpeta / "revision-humana.json").read_text(encoding="utf-8"))
    comprobar_archivos(carpeta, formulario, casos, protocolo)
    resultado = evaluar_formulario(formulario, casos["casos"])
    print(json.dumps(resultado, ensure_ascii=True, indent=2))
    return 0 if resultado["formulario_completo"] else 1


if __name__ == "__main__":
    sys.exit(main())
