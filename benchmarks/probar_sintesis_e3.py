"""Prueba una sintesis aislada con hechos calculados y un perfil sintetico.

Python escribe las secciones factuales; el SLM escribe solo la sintesis.
Conserva la respuesta cruda y el candidato aunque los controles lo rechacen.
No cambia el backend existente ni acredita fidelidad global del modelo.
"""

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from benchmark import equipo_desde_hardware, info_hardware  # noqa: E402
from evaluar_e3 import Muestreo, api_ps, coincide, guardar, OPCIONES, URL  # noqa: E402
import interpretador as it  # noqa: E402
from importar_gguf import nombre_modelo, sha256_archivo  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
OPCIONES_SINTESIS = {**OPCIONES, "num_predict": 220}
# Nombres oficiales: instrumento-chaside.md, seccion 1.1. Sin reescalamiento.
NOMBRES_AREAS = dict(zip("CHASIDE", (
    "Administrativa", "Humanidades/Sociales/Juridicas", "Artistica",
    "Ciencias de la Salud", "Ensenanzas Tecnicas", "Defensa y Seguridad",
    "Ciencias Experimentales",
)))
SYSTEM_SINTESIS = (
    "Eres un redactor de apoyo psicopedagogico. Escribe solamente un parrafo "
    "de una o dos frases en espanol sin tildes: una actividad de estudio opcional "
    "y un material concreto para realizarla. Recibes lecturas ya verificadas; "
    "integralas sin recalcularlas ni enumerarlas. Usa los dominios permitidos "
    "solo para el ejemplo. Si no hay dominios permitidos, usa un ejemplo neutro. "
    "Evita copiar instrucciones, cifras, nombres de tests, etiquetas de polos, "
    "bandas, diagnosticos, carreras y afirmaciones sobre capacidades. "
    "No escribas encabezados, listas ni el aviso no clinico; el backend lo agrega."
)


def hechos_para_sintesis(perfil):
    """Proyecta lecturas, sin puntajes, identificadores ni polos debiles."""
    lectura = it.calcular_lecturas(perfil)
    hechos = {}
    for campo in ("ils", "personalidad"):
        hechos[campo] = {}
        for eje, dato in lectura[campo].items():
            descripcion = dato["banda"]
            if descripcion in ("preferencia", "preferencia marcada"):
                descripcion += " hacia " + dato["polo_mayor"]
            hechos[campo][eje] = descripcion
    hechos["dominios_para_ejemplos"] = [
        NOMBRES_AREAS[a] for a, dato in lectura["chaside"].items()
        if dato["banda"] == "alta"
    ]
    return hechos


def mensajes_sintesis(hechos):
    return [
        {"role": "system", "content": SYSTEM_SINTESIS},
        {"role": "user", "content": "HECHOS VERIFICADOS:\n" + json.dumps(hechos, ensure_ascii=True, indent=2)
         + "\nRedacta directamente la propuesta. Usa formatos variados si no hay "
         "preferencia marcada de estilos. No asumas una materia ni recursos ya asignados."},
    ]


def identidad_modelo(digest, control_base=False, control_3b=False):
    """El hash del GGUF ajustado nunca se atribuye al modelo base de control."""
    if control_base and control_3b:
        raise ValueError("elige un solo modelo de control")
    modelo = "qwen2.5:3b" if control_3b else "qwen2.5:1.5b" if control_base else nombre_modelo(digest)
    return {"modelo": modelo,
            "condicion": "control_3b" if control_3b else "control_base" if control_base else "ajustado",
            "gguf_sha256": None if control_base or control_3b else digest,
            "gguf_ajustado_referencia_sha256": digest}


def armar_candidato(perfil, sintesis):
    """La procedencia es explicita: filas de Python y sintesis cruda del SLM."""
    filas = it.filas_baremos(perfil)
    partes = []
    for titulo, campo in zip(it.SECCIONES[:3], ("ils", "personalidad", "chaside")):
        partes.append(titulo + "\n\n" + "\n".join(filas[campo]))
    partes.append(it.SECCIONES[3] + "\n\n" + sintesis.strip())
    return it.agregar_aviso("\n\n".join(partes))


def validar_candidato(perfil, sintesis, motivo_fin="stop"):
    resultado = it.validar_interpretacion(armar_candidato(perfil, sintesis), perfil, True)
    if motivo_fin == "length":
        resultado["errores"].append("sintesis truncada por el limite de tokens")
        resultado["ok"] = False
    return resultado


def inferir(modelo, mensajes):
    prompt = ("<|im_start|>system\n" + mensajes[0]["content"] + "<|im_end|>\n"
              + "<|im_start|>user\n" + mensajes[1]["content"] + "<|im_end|>\n<|im_start|>assistant\n")
    muestreo = Muestreo(modelo)
    muestreo.start()
    inicio = time.perf_counter()
    try:
        respuesta = requests.post(URL + "/api/generate", json={
            "model": modelo, "prompt": prompt, "raw": True, "stream": False,
            "keep_alive": "10m", "options": OPCIONES_SINTESIS,
        }, timeout=300)
        latencia = time.perf_counter() - inicio
        respuesta.raise_for_status()
        datos = respuesta.json()
    finally:
        muestreo.terminar()
    memoria = muestreo.resultado(api_ps())
    return datos, latencia, memoria


def texto_nuevo(ruta, texto):
    with ruta.open("x", encoding="utf-8") as archivo:
        archivo.write(texto)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--perfil", type=Path, default=Path("perfiles/brutos/ejemplo-perfil-bruto-dominante.json"))
    parser.add_argument("--gguf", type=Path, default=Path("modelos/modelo-q4_k_m.gguf"))
    parser.add_argument("--dry-run", action="store_true")
    controles = parser.add_mutually_exclusive_group()
    controles.add_argument("--control-base", action="store_true", help="control con qwen2.5:1.5b ya instalado, mismo prompt y parametros")
    controles.add_argument("--control-3b", action="store_true", help="control con qwen2.5:3b ya instalado, mismo prompt y parametros")
    args = parser.parse_args(argv)
    entrada = json.loads(args.perfil.read_text(encoding="utf-8-sig"))
    if not isinstance(entrada, dict) or entrada.get("origen") != "sintetico":
        raise SystemExit("[FALLO] esta prueba publica solo admite perfiles sinteticos")
    perfil = it.cargar_perfil(args.perfil)
    inicio = time.perf_counter()
    hechos = hechos_para_sintesis(perfil)
    mensajes = mensajes_sintesis(hechos)
    preparacion_s = time.perf_counter() - inicio
    if args.dry_run:
        print(json.dumps({"hechos_enviados": hechos, "mensajes": mensajes}, indent=2, ensure_ascii=True))
        return 0
    hardware = info_hardware()
    equipo = equipo_desde_hardware(hardware)
    if not equipo:
        raise SystemExit("[FALLO] equipo no registrado en benchmarks/equipos/")
    digest = sha256_archivo(args.gguf)
    identidad = identidad_modelo(digest, args.control_base, args.control_3b)
    modelo = identidad["modelo"]
    inventario = requests.get(URL + "/api/tags", timeout=15)
    inventario.raise_for_status()
    registro = next((m for m in inventario.json().get("models", []) if coincide(m["name"], modelo)), None)
    if registro is None:
        raise SystemExit("[FALLO] el modelo solicitado debe estar instalado; no se descargara otro")
    for activo in api_ps().get("models", []):
        if not coincide(activo["name"], modelo):
            raise SystemExit("[FALLO] otro modelo cargado; no se mezclara su RAM")
        liberacion = requests.post(URL + "/api/generate", json={"model": activo["name"], "keep_alive": 0}, timeout=120)
        liberacion.raise_for_status()
    marca = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    carpeta = RAIZ / "benchmarks/resultados" / equipo / ("e3-sintesis-" + marca)
    carpeta.mkdir(parents=True, exist_ok=False)
    fuentes = ("benchmarks/probar_sintesis_e3.py", "poc_slm/lectura_baremos.py", "poc_slm/interpretador.py",
               "docs/especificaciones/baremos-psicometricos.md", "docs/especificaciones/instrumento-chaside.md")
    procedencia = {"secciones_1_a_3": "Python: puntajes originales y filas calculadas",
                   "seccion_4": "SLM: respuesta cruda, solo se recortan espacios exteriores",
                   "aviso_no_clinico": "backend"}
    guardar(carpeta / "protocolo.json", {"fecha_utc": marca, **identidad, "hardware": hardware,
        "registro_modelo_ollama": registro, "perfil": args.perfil.as_posix(), "perfil_sha256": sha256_archivo(args.perfil),
        "lectura_calculada": it.calcular_lecturas(perfil), "hechos_enviados": hechos, "mensajes": mensajes,
        "opciones": OPCIONES_SINTESIS, "procedencia_salida": procedencia,
        "fuentes_sha256": {n: sha256_archivo(RAIZ / n) for n in fuentes},
        "alcance": "Un fixture conocido, una generacion, sin reintentos ni seleccion de respuestas. Nueva tarea y limite de salida; no comparacion causal de velocidad ni fidelidad global."})
    calentamiento = requests.post(URL + "/api/generate", json={"model": modelo, "prompt": "Responde listo",
        "stream": False, "keep_alive": "10m", "options": {**OPCIONES_SINTESIS, "num_predict": 8}}, timeout=180)
    calentamiento.raise_for_status()
    ps = api_ps()
    guardar(carpeta / "calentamiento.json", {"respuesta": calentamiento.json(), "api_ps": ps})
    cargados = [m for m in ps.get("models", []) if coincide(m["name"], modelo)]
    if not cargados or any(m.get("size_vram") != 0 for m in cargados):
        raise SystemExit("[FALLO] el calentamiento no confirma CPU; se conserva el protocolo")
    print("Generando solo la sintesis de", perfil["id"], "en CPU...", flush=True)
    datos, latencia, memoria = inferir(modelo, mensajes)
    sintesis = datos.get("response", "")
    validacion = validar_candidato(perfil, sintesis, datos.get("done_reason"))
    duracion = datos.get("eval_duration", 0)
    tasa = datos.get("eval_count", 0) * 1e9 / duracion if duracion else None
    caso = {**identidad, "perfil_id": perfil["id"], "respuesta_ollama": datos,
        "latencia_sintesis_s": latencia, "preparacion_hechos_s": preparacion_s,
        "tokens_por_s": tasa, "memoria": memoria, "validacion_parcial": validacion,
        "revision_utilidad_y_fidelidad_integral": "pendiente", "procedencia_salida": procedencia}
    guardar(carpeta / "respuesta.json", caso)
    texto_nuevo(carpeta / "sintesis-cruda.md", sintesis)
    texto_nuevo(carpeta / "perfil-candidato.md", armar_candidato(perfil, sintesis))
    ram = memoria["ram_pico_rss_bytes"]
    lineas = ["# Ensayo de sintesis aislada con hechos calculados", "",
        f"Modelo de sintesis: `{modelo}`. Condicion: `{identidad['condicion']}`.", "",
        "Un solo perfil sintetico conocido, una respuesta sin reintentos. Calentamiento excluido de la latencia.",
        "Python construye las tres secciones de datos. Solo la sintesis procede del SLM; el aviso procede del backend.",
        "La conservacion de puntajes por Python no acredita fidelidad numerica del modelo.",
        "El prompt y el limite de salida cambiaron; las latencias previas de perfiles completos no constituyen un control comparable.", "",
        "| Medida | Resultado |", "|---|---:|",
        f"| Latencia de la sintesis (s) | {latencia:.2f} |",
        f"| Tokens generados | {datos.get('eval_count')} |",
        f"| Tokens/s | {tasa:.2f} |" if tasa is not None else "| Tokens/s | N/D |",
        f"| RAM pico RSS (GB decimal) | {ram / 1e9:.3f} |" if ram is not None else "| RAM pico RSS | N/D |",
        f"| VRAM del modelo (bytes) | {memoria['vram_modelo_max_bytes']} |",
        f"| CPU verificada | {memoria['cpu_verificada']} |",
        f"| Aceptacion automatica parcial del candidato | {validacion['ok']} |", "",
        "## Hallazgos automaticos", ""]
    lineas += ["- " + e for e in validacion["errores"]] or ["Sin hallazgos en los controles parciales. Utilidad y fidelidad integral pendientes de revision."]
    lineas += ["", "## Archivos", "", "- [Protocolo y hechos enviados](protocolo.json)",
        "- [Respuesta cruda y mediciones](respuesta.json)", "- [Sintesis original](sintesis-cruda.md)",
        "- [Candidato con procedencia mixta](perfil-candidato.md)", ""]
    texto_nuevo(carpeta / "informe.md", "\n".join(lineas))
    relativo = carpeta.relative_to(RAIZ).as_posix()
    fila = (f"| {marca[:4]}-{marca[4:6]}-{marca[6:8]} | persona-1 con asistencia de IA | Probar sintesis aislada con hechos calculados (#51, #52) | "
        f"[Ensayo](../{relativo}/informe.md): {modelo}, {perfil['id']}; latencia sintesis {latencia:.2f} s; "
        f"CPU verificada={memoria['cpu_verificada']}; VRAM del modelo={memoria['vram_modelo_max_bytes']} bytes; "
        f"aceptacion automatica parcial={validacion['ok']} | Python escribe las secciones factuales y el SLM solo la sintesis. "
        "Conservar respuesta y candidato aunque fallen; utilidad y fidelidad integral pendientes. Sin nueva validacion global ni comparacion causal con perfiles completos |\n")
    with (RAIZ / "experimentos/bitacora.md").open("a", encoding="utf-8") as archivo:
        archivo.write(fila)
    print("Sintesis cruda:\n" + sintesis, flush=True)
    print("Informe:", carpeta / "informe.md", flush=True)
    return 0 if validacion["ok"] and memoria["cpu_verificada"] else 1


if __name__ == "__main__":
    sys.exit(main())
