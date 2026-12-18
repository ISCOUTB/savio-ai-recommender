"""Pruebas del validador de perfiles de Entrega 2 (validar-perfiles.py).

Uso (desde la raiz del repositorio):
    python -m pytest tests/test_validar_perfiles.py
"""

import copy
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
VALIDADOR = BASE / "docs" / "especificaciones" / "validar-perfiles.py"

PERFIL_VALIDO = {
    "estudiante_id": "test-001",
    "origen": "simulado",
    "estilos_aprendizaje": {
        "modelo": "felder_silverman",
        "puntajes": {
            "activo_reflexivo": 1.7,
            "sensorial_intuitivo": 4.6,
            "visual_verbal": 1.7,
            "secuencial_global": 3.2,
        },
        "preferencias": ["activo", "intuitivo", "visual"],
        "descripcion_para_prompt": "Aprende mejor con ejemplos practicos y esquemas visuales.",
    },
    "personalidad": {
        "rasgos": {
            "introversion_extraversion": 4.1,
            "autonomia": 2.1,
            "metodicidad": 4.6,
            "apertura": 1.9,
        },
        "resumen_conductual": "Colabora bien en foros y prefiere secuencia definida.",
        "preferencias_trabajo": ["colaborativo", "secuencia definida"],
    },
    "chaside": {
        "areas": {
            "C": 2.1,
            "H": 3.0,
            "A": 2.7,
            "S": 1.9,
            "I": 3.3,
            "D": 1.3,
            "E": 2.4,
        },
        "areas_dominantes": ["I", "H"],
        "descripcion_para_analogias": "Conectar con sistemas y comunicacion clara.",
    },
}

ESTRATOS_METADATOS = {
    "semilla": 2026,
    "n": 1,
    "perfiles": [
        {
            "id": "SINT-001",
            "escenario_chaside": "plano",
            "area_dominante": "C",
            "particion": "train",
        }
    ],
}


def escribir_json(ruta: Path, contenido: dict) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(contenido, ensure_ascii=True, indent=2), encoding="utf-8")
    return ruta


def ejecutar_validador(objetivo: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(VALIDADOR), str(objetivo)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def test_ignora_estratos_en_subcarpeta_sinteticos(tmp_path: Path):
    escribir_json(tmp_path / "perfil-valido.json", copy.deepcopy(PERFIL_VALIDO))
    escribir_json(tmp_path / "sinteticos" / "estratos.json", copy.deepcopy(ESTRATOS_METADATOS))

    res = ejecutar_validador(tmp_path)

    assert res.returncode == 0, res.stdout + res.stderr
    assert "Resumen: 1/1 validos" in res.stdout
    assert "estratos.json" not in res.stdout


def test_valida_otros_json_en_sinteticos_e_ignora_brutos(tmp_path: Path):
    escribir_json(tmp_path / "perfil-valido.json", copy.deepcopy(PERFIL_VALIDO))
    escribir_json(tmp_path / "brutos" / "perfil-bruto.json", {"id": "BRUTO-001", "origen": "sintetico"})
    escribir_json(tmp_path / "sinteticos" / "estratos.json", copy.deepcopy(ESTRATOS_METADATOS))
    perfil_sintetico = copy.deepcopy(PERFIL_VALIDO)
    perfil_sintetico["estudiante_id"] = "sint-001"
    escribir_json(tmp_path / "sinteticos" / "perfil-sintetico.json", perfil_sintetico)

    res = ejecutar_validador(tmp_path)

    assert res.returncode == 0, res.stdout + res.stderr
    assert "Resumen: 2/2 validos" in res.stdout
    assert "perfil-sintetico.json: OK" in res.stdout
    assert "perfil-bruto.json" not in res.stdout
    assert "estratos.json" not in res.stdout


def test_rechaza_json_invalido_en_sinteticos(tmp_path: Path):
    escribir_json(tmp_path / "sinteticos" / "resumen.json", {"semilla": 2026, "n": 0})

    res = ejecutar_validador(tmp_path)

    assert res.returncode == 1
    assert "resumen.json: INVALIDO (schema)" in res.stdout
    assert "Resumen: 0/1 validos" in res.stdout


def test_ignora_estratos_en_carpeta_objetivo_directa(tmp_path: Path):
    escribir_json(tmp_path / "estratos.json", copy.deepcopy(ESTRATOS_METADATOS))

    res = ejecutar_validador(tmp_path)

    assert res.returncode == 0, res.stdout + res.stderr
    assert "No hay perfiles JSON" in res.stdout
    assert "estratos.json" not in res.stdout


def test_valida_perfiles_en_subcarpetas_no_excluidas(tmp_path: Path):
    escribir_json(tmp_path / "perfil-raiz.json", copy.deepcopy(PERFIL_VALIDO))
    perfil_real = copy.deepcopy(PERFIL_VALIDO)
    perfil_real["estudiante_id"] = "real-001"
    perfil_real["origen"] = "real"
    escribir_json(tmp_path / "reales" / "persona-1.json", perfil_real)

    res = ejecutar_validador(tmp_path)

    assert res.returncode == 0, res.stdout + res.stderr
    assert "Resumen: 2/2 validos" in res.stdout


def test_rechaza_perfil_invalido(tmp_path: Path):
    invalido = copy.deepcopy(PERFIL_VALIDO)
    invalido["estilos_aprendizaje"]["puntajes"]["activo_reflexivo"] = 2.0
    escribir_json(tmp_path / "perfil-invalido.json", invalido)

    res = ejecutar_validador(tmp_path)

    assert res.returncode == 1
    assert "INVALIDO (semantica)" in res.stdout
    assert "Resumen: 0/1 validos" in res.stdout
