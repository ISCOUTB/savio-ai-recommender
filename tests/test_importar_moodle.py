"""Pruebas de regresion para importar-moodle y su enlace con prompt_builder (E2-10 -> E2-11).

Verifica sin Docker ni Moodle:
1. Que prompt_builder genere poc_slm/recomendaciones/semana_<n>.jsonl y que
   importar-moodle lo encuentre y consuma por defecto.
2. Que se separen correctamente `recurso_elegido` (salida de E2-10) y
   `recurso_id` (evento de feedback de E2-11), manteniendo compatibilidad con
   registros legados y omitiendo registros incompletos sin lanzar KeyError.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "poc_slm"))

import feedback_tracker as ft  # noqa: E402
import prompt_builder as pb  # noqa: E402

SALIDA_SLM_VALIDA = """## Recurso recomendado
`tde-s1-B` - Guia de lectura analitica: dos ensayos modelo y glosario

## Justificacion pedagogica
El perfil muestra preferencia verbal y reflexiva, con alta apertura: una guia
escrita con dos ensayos anotados permite analisis pausado y trabajo individual.

## Razon de descarte
- `tde-s1-A`: diagrama de 15 minutos sin produccion propia; no aprovecha el canal verbal.
- `tde-s1-C`: taller de 60 minutos centrado en producir texto; no coincide con la preferencia reflexiva.
"""


def _fila_moodle(completed_id: int, idnumber: str, util: str, momento: int, userid: int = 7) -> dict:
    return {
        "completed_id": completed_id,
        "userid": userid,
        "idnumber": idnumber,
        "timemodified": momento,
        "respuestas": [
            {"label": "util", "typ": "multichoice", "presentation": "r>>>>>S\u00ed|No<<<<<1", "value": util},
            {"label": "likert", "typ": "multichoice", "presentation": "r>>>>>1|2|3|4|5<<<<<1", "value": "5"},
            {"label": "comentario", "typ": "textarea", "presentation": "30|5", "value": "Muy claro."},
        ],
    }


def test_prompt_builder_genera_semana_jsonl_y_importar_moodle_lo_consume(tmp_path, monkeypatch):
    """E2-10 debe producir semana_<n>.jsonl y E2-11 debe consumirlo sin pasar --recomendaciones."""
    dir_recs = tmp_path / "recomendaciones"
    monkeypatch.setattr(pb, "DIR_RECOMENDACIONES", dir_recs, raising=False)
    monkeypatch.setattr(ft, "DIR_RECOMENDACIONES", dir_recs)
    monkeypatch.setattr(
        pb,
        "llamar_ollama",
        lambda system_prompt, prompt_usuario, modelo, temperatura: {
            "response": SALIDA_SLM_VALIDA,
            "eval_count": 120,
            "eval_duration": 1_000_000_000,
        },
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "prompt_builder.py",
            "--perfil",
            str(RAIZ / "perfiles" / "ejemplo-perfil-textual.json"),
            "--recursos",
            str(RAIZ / "poc_slm" / "recursos" / "semana_1.json"),
            "--json",
        ],
    )

    codigo = pb.main()
    assert codigo == 0

    archivo_semana = dir_recs / "semana_1.jsonl"
    assert archivo_semana.exists(), "prompt_builder no genero semana_1.jsonl"
    lineas = [json.loads(l) for l in archivo_semana.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(lineas) == 1
    assert lineas[0]["estudiante_id"] == "demo-002"
    assert lineas[0]["recurso_elegido"] == "tde-s1-B"

    momento = int(datetime(2026, 10, 22, 11, 0, tzinfo=timezone.utc).timestamp())
    salida_feedback = tmp_path / "feedback.jsonl"
    importados, omitidos = ft.importar_moodle(
        semana=1,
        actividad="Feedback semana 1",
        archivo=salida_feedback,
        recomendaciones=None,
        filas=[_fila_moodle(10, "demo-002", "1", momento)],
    )

    assert omitidos == 0
    assert len(importados) == 1
    assert importados[0]["recurso_id"] == "tde-s1-B"
    assert "recurso_elegido" not in importados[0]
    assert importados[0]["recomendacion_id"] == lineas[0]["recomendacion_id"]


def test_importar_moodle_lee_recurso_elegido_sin_confundir_con_recurso_id(tmp_path):
    """Un registro JSONL de E2-10 trae `recurso_elegido`; el evento de feedback debe emitir `recurso_id`."""
    ejemplo = json.loads(
        (RAIZ / "poc_slm" / "feedback" / "ejemplo_recomendacion_e2_10.json").read_text(encoding="utf-8")
    )
    assert "recurso_elegido" in ejemplo and "recurso_id" not in ejemplo

    recs_jsonl = tmp_path / "semana_1.jsonl"
    recs_jsonl.write_text(json.dumps(ejemplo, ensure_ascii=False) + "\n", encoding="utf-8")

    momento = int(datetime(2026, 10, 22, 11, 0, tzinfo=timezone.utc).timestamp())
    salida_feedback = tmp_path / "feedback.jsonl"
    importados, omitidos = ft.importar_moodle(
        semana=1,
        actividad="Feedback semana 1",
        archivo=salida_feedback,
        recomendaciones=recs_jsonl,
        filas=[_fila_moodle(11, "demo-002", "1", momento)],
    )

    assert omitidos == 0
    assert len(importados) == 1
    evento = importados[0]
    assert evento["recurso_id"] == "tde-s1-B"
    assert "recurso_elegido" not in evento
    assert evento["resultado"] == "acierto"
    ft.validar_evento(evento, ft.cargar_schema())


def test_importar_moodle_acepta_json_individual_de_prompt_builder(tmp_path):
    """--recomendaciones tambien debe aceptar un archivo JSON indentado de --guardar-json."""
    ejemplo_json = RAIZ / "poc_slm" / "feedback" / "ejemplo_recomendacion_e2_10.json"
    momento = int(datetime(2026, 10, 22, 11, 0, tzinfo=timezone.utc).timestamp())
    salida_feedback = tmp_path / "feedback.jsonl"

    importados, omitidos = ft.importar_moodle(
        semana=1,
        actividad="Feedback semana 1",
        archivo=salida_feedback,
        recomendaciones=ejemplo_json,
        filas=[_fila_moodle(12, "demo-002", "2", momento)],
    )

    assert omitidos == 0
    assert len(importados) == 1
    assert importados[0]["recurso_id"] == "tde-s1-B"
    assert importados[0]["util"] is False
    assert importados[0]["resultado"] == "descache"


def test_prioridad_recurso_elegido_respaldo_legado_y_registro_incompleto(tmp_path, capsys):
    """Prioriza recurso_elegido, mantiene respaldo con recurso_id y omite sin KeyError si faltan ambos."""
    recs_jsonl = tmp_path / "semana_1.jsonl"
    registros = [
        {
            "recomendacion_id": "rec-ambos",
            "estudiante_id": "est-ambos",
            "semana": 1,
            "recurso_elegido": "tde-s1-B",
            "recurso_id": "tde-s1-A",
        },
        {
            "recomendacion_id": "rec-legado",
            "estudiante_id": "est-legado",
            "semana": 1,
            "recurso_id": "tde-s1-C",
        },
        {
            "recomendacion_id": "rec-sin-recurso",
            "estudiante_id": "est-sin-recurso",
            "semana": 1,
        },
    ]
    recs_jsonl.write_text("\n".join(json.dumps(r) for r in registros) + "\n", encoding="utf-8")

    momento = int(datetime(2026, 10, 22, 11, 0, tzinfo=timezone.utc).timestamp())
    filas = [
        _fila_moodle(21, "est-ambos", "1", momento, userid=21),
        _fila_moodle(22, "est-legado", "1", momento, userid=22),
        _fila_moodle(23, "est-sin-recurso", "1", momento, userid=23),
    ]
    salida_feedback = tmp_path / "feedback.jsonl"

    importados, omitidos = ft.importar_moodle(
        semana=1,
        actividad="Feedback semana 1",
        archivo=salida_feedback,
        recomendaciones=recs_jsonl,
        filas=filas,
    )

    por_est = {e["estudiante_id"]: e["recurso_id"] for e in importados}
    assert por_est == {"est-ambos": "tde-s1-B", "est-legado": "tde-s1-C"}
    assert omitidos == 1
    assert "respuesta Moodle 23 omitida" in capsys.readouterr().err


def test_cli_importar_moodle_consume_semana_jsonl_por_defecto(tmp_path, monkeypatch, capsys):
    """El subcomando CLI `importar-moodle` lee semana_<n>.jsonl desde DIR_RECOMENDACIONES."""
    dir_recs = tmp_path / "recomendaciones"
    ejemplo = json.loads(
        (RAIZ / "poc_slm" / "feedback" / "ejemplo_recomendacion_e2_10.json").read_text(encoding="utf-8")
    )
    assert hasattr(pb, "registrar_recomendacion"), "prompt_builder debe exponer registrar_recomendacion"
    ruta_generada = pb.registrar_recomendacion(ejemplo, dir_recs)
    assert ruta_generada == dir_recs / "semana_1.jsonl"
    assert ruta_generada.exists()

    momento = int(datetime(2026, 10, 22, 11, 0, tzinfo=timezone.utc).timestamp())
    salida_feedback = tmp_path / "feedback.jsonl"

    monkeypatch.setattr(ft, "DIR_RECOMENDACIONES", dir_recs)
    monkeypatch.setattr(
        ft,
        "consultar_moodle",
        lambda actividad: [_fila_moodle(31, "demo-002", "1", momento)],
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "feedback_tracker.py",
            "importar-moodle",
            "--semana",
            "1",
            "--archivo",
            str(salida_feedback),
        ],
    )

    ft.main()

    salida = capsys.readouterr().out
    assert "[OK] 1 eventos importados" in salida
    eventos = ft.cargar_feedback(salida_feedback)
    assert len(eventos) == 1
    assert eventos[0]["recurso_id"] == "tde-s1-B"
    assert "recurso_elegido" not in eventos[0]
