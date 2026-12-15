"""Chequeos de regresion del modulo de feedback y metricas E2-11 (sin pytest).

Uso (desde la raiz del repositorio, con el entorno virtual activo):
    python poc_slm/test_feedback_tracker.py

Verifica la integridad de docs/especificaciones/feedback.schema.json, la
validacion de eventos (incluyendo coherencia util <-> resultado, rangos Likert
y formato de fecha), la persistencia en JSON Lines (.jsonl), la importacion de
respuestas de Moodle (con filas de prueba, sin Docker) y el calculo matematico
de las tasas de acierto y descache.
"""

import contextlib
import io
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import jsonschema

sys.path.insert(0, str(Path(__file__).resolve().parent))

import feedback_tracker as ft  # noqa: E402


def caso(nombre: str) -> None:
    print(f"[TEST] {nombre}")


def error_de(evento: dict, schema: dict) -> str | None:
    """Devuelve el motivo del rechazo, o None si el evento es valido."""
    try:
        ft.validar_evento(evento, schema)
    except ValueError as e:
        return str(e)
    return None


def fila_moodle(completed_id: int, idnumber: str, util: str, momento: int, userid: int = 7) -> dict:
    """Respuesta ficticia con la forma que devuelve consultar_moodle()."""
    return {
        "completed_id": completed_id,
        "userid": userid,
        "idnumber": idnumber,
        "timemodified": momento,
        "respuestas": [
            # \u00ed: Moodle puede mostrar la opcion "Si" con tilde
            {"label": "util", "typ": "multichoice", "presentation": "r>>>>>S\u00ed|No<<<<<1", "value": util},
            {"label": "likert", "typ": "multichoice", "presentation": "r>>>>>1|2|3|4|5<<<<<1", "value": "4"},
            {"label": "comentario", "typ": "textarea", "presentation": "30|5", "value": "Practico."},
        ],
    }


def main() -> int:
    fallos: list[str] = []

    caso("schema feedback.schema.json es valido bajo Draft-07")
    try:
        schema = ft.cargar_schema()
        jsonschema.Draft7Validator.check_schema(schema)
    except Exception as e:
        fallos.append(f"feedback.schema.json invalido: {e}")
        schema = {}

    caso("evento completo valido (con likert y comentario)")
    ev_ok = ft.construir_evento(
        recomendacion_id="rec-demo-002-s1-b0557548",
        estudiante_id="demo-002",
        semana=1,
        recurso_id="tde-s1-B",
        util=True,
        likert=5,
        comentario="Excelente guia analitica.",
        fecha=datetime(2026, 10, 22, 10, 0, tzinfo=timezone.utc),
    )
    errores_ok = error_de(ev_ok, schema)
    if errores_ok:
        fallos.append(f"evento valido fue rechazado: {errores_ok}")
    if ev_ok.get("resultado") != "acierto":
        fallos.append(f"resultado esperado 'acierto', llego {ev_ok.get('resultado')!r}")

    caso("evento minimo valido (sin opcionales likert ni comentario)")
    ev_min = ft.construir_evento(
        recomendacion_id="rec-demo-001-s1-53ef6765",
        estudiante_id="demo-001",
        semana=1,
        recurso_id="tde-s1-C",
        util=False,
        fecha=datetime(2026, 10, 22, 10, 5, tzinfo=timezone.utc),
    )
    if "likert" in ev_min or "comentario" in ev_min:
        fallos.append("evento minimo no debe incluir claves opcionales vacias")
    if ev_min.get("resultado") != "descache":
        fallos.append(f"resultado esperado 'descache', llego {ev_min.get('resultado')!r}")
    errores_min = error_de(ev_min, schema)
    if errores_min:
        fallos.append(f"evento minimo valido fue rechazado: {errores_min}")

    caso("rechaza incoherencia entre util y resultado")
    ev_incoherente = dict(ev_ok, resultado="descache")
    if not error_de(ev_incoherente, schema):
        fallos.append("no se detecto incoherencia util=True con resultado='descache'")

    caso("rechaza escala Likert fuera de rango 1..5")
    for valor_invalido in (0, 6, -1):
        ev_likert = dict(ev_ok, likert=valor_invalido)
        if not error_de(ev_likert, schema):
            fallos.append(f"no se rechazo likert={valor_invalido}")

    caso("rechaza propiedades no declaradas (additionalProperties: false)")
    ev_extra = dict(ev_ok, campo_inventado="x")
    if not error_de(ev_extra, schema):
        fallos.append("no se rechazo una propiedad adicional no declarada")

    caso("rechaza fecha que no sea ISO 8601 o no tenga zona horaria")
    for fecha_invalida in ("22/10/2026", "2026-10-22T10:00:00"):
        if not error_de(dict(ev_ok, fecha=fecha_invalida), schema):
            fallos.append(f"no se rechazo fecha={fecha_invalida!r}")

    caso("importa respuestas de Moodle y las une con su recomendacion (sin Docker)")
    with tempfile.TemporaryDirectory() as tmpdir:
        recs = Path(tmpdir) / "semana_1.jsonl"
        recs.write_text(json.dumps({
            "recomendacion_id": "rec-demo-003-s1-263363f9",
            "estudiante_id": "demo-003",
            "semana": 1,
            "recurso_id": "tde-s1-C",
        }) + "\n", encoding="utf-8")
        ruta_tmp = Path(tmpdir) / "feedback.jsonl"
        momento = int(datetime(2026, 10, 22, 11, 0, tzinfo=timezone.utc).timestamp())
        filas = [
            fila_moodle(1, "demo-003", "1", momento),
            fila_moodle(2, "demo-003", "1", momento, userid=0),  # anonima
            fila_moodle(3, "sin-recomendacion", "1", momento),
        ]
        with contextlib.redirect_stderr(io.StringIO()):
            importados, omitidos = ft.importar_moodle(1, "Feedback semana 1", ruta_tmp, recs, filas)
            repetidos, _ = ft.importar_moodle(1, "Feedback semana 1", ruta_tmp, recs, filas)
            # El estudiante edita su respuesta: cambia la fecha y entra como evento nuevo
            editados, _ = ft.importar_moodle(
                1, "Feedback semana 1", ruta_tmp, recs, [fila_moodle(1, "demo-003", "2", momento + 60)])
        esperado = {
            "recomendacion_id": "rec-demo-003-s1-263363f9",
            "estudiante_id": "demo-003",
            "semana": 1,
            "recurso_id": "tde-s1-C",
            "util": True,
            "resultado": "acierto",
            "fecha": "2026-10-22T06:00:00-05:00",
            "likert": 4,
            "comentario": "Practico.",
        }
        if importados != [esperado]:
            fallos.append(f"importacion de Moodle inesperada: {importados}")
        if omitidos != 2:
            fallos.append(f"se esperaban 2 respuestas omitidas, llegaron {omitidos}")
        if repetidos:
            fallos.append("reimportar las mismas respuestas duplico eventos")
        if [e["util"] for e in editados] != [False]:
            fallos.append(f"la respuesta editada no entro como evento nuevo: {editados}")

    caso("persistencia JSONL y calculo de KPIs (Tasa de Acierto y Descache)")
    with tempfile.TemporaryDirectory() as tmpdir:
        ruta_tmp = Path(tmpdir) / "test_eventos.jsonl"
        for n, (util, likert) in enumerate([(True, 5), (True, 4), (False, 2), (True, 5), (True, 5)], start=1):
            evento = ft.construir_evento(f"rec-{n}", f"demo-{n}", 1, "tde-s1-A" if n < 4 else "tde-s1-B", util, likert)
            ft.registrar_feedback(evento, ruta_tmp, schema)

        try:
            ft.registrar_feedback(dict(evento, likert=9), ruta_tmp, schema)
            fallos.append("registrar_feedback acepto un evento invalido")
        except ValueError:
            pass
        cargados = ft.cargar_feedback(ruta_tmp, schema)
        if len(cargados) != 5:
            fallos.append(f"se esperaban 5 eventos cargados, llegaron {len(cargados)}")

        kpis = ft.calcular_kpis(cargados)
        for clave, valor in {
            "total_evaluadas": 5, "aciertos": 4, "descaches": 1, "tasa_acierto": 80.0,
            "tasa_descache": 20.0, "likert_promedio": 4.2, "contradicciones_util_likert": 0,
        }.items():
            if kpis[clave] != valor:
                fallos.append(f"{clave} esperado {valor}, llego {kpis[clave]}")
        if {r: k["tasa_acierto"] for r, k in kpis["por_recurso"].items()} != {"tde-s1-A": 66.67, "tde-s1-B": 100.0}:
            fallos.append(f"tasas por recurso inesperadas: {kpis['por_recurso']}")

        # Si cambia la respuesta cuenta solo la ultima; util=False con 5 estrellas es contradiccion
        ft.registrar_feedback(ft.construir_evento("rec-5", "demo-5", 1, "tde-s1-B", False, 5), ruta_tmp, schema)
        with ruta_tmp.open("a", encoding="utf-8") as f:
            f.write("{linea corrupta\n")
        with contextlib.redirect_stderr(io.StringIO()):
            kpis = ft.calcular_kpis(ft.cargar_feedback(ruta_tmp, schema))
        for clave, valor in {
            "eventos_registrados": 6, "duplicados_descartados": 1, "total_evaluadas": 5,
            "tasa_acierto": 60.0, "contradicciones_util_likert": 1,
        }.items():
            if kpis[clave] != valor:
                fallos.append(f"tras cambiar la respuesta, {clave} esperado {valor}, llego {kpis[clave]}")

    caso("calculo de KPIs con lista vacia no divide por cero")
    vacio = ft.calcular_kpis([])
    if vacio["total_evaluadas"] != 0 or any(
            vacio[c] is not None for c in ("tasa_acierto", "tasa_descache", "likert_promedio")):
        fallos.append(f"KPIs para lista vacia incorrectos: {vacio}")

    print()
    if fallos:
        print(f"FALLARON {len(fallos)} chequeo(s):")
        for fallo in fallos:
            print(f"  - {fallo}")
        return 1
    print("OK: todos los chequeos de feedback_tracker pasaron")
    return 0


if __name__ == "__main__":
    sys.exit(main())
