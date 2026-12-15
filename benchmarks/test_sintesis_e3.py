"""Controles de la tarea aislada de sintesis; textos ficticios, sin inferencia."""

import contextlib
import copy
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import probar_sintesis_e3 as prueba  # noqa: E402
import reauditar_sintesis_e3 as revision  # noqa: E402
import validar_revision_humana_sintesis as humana  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PERFIL = RAIZ / "perfiles/brutos/ejemplo-perfil-bruto-dominante.json"


class PruebasSintesis(unittest.TestCase):
    def setUp(self):
        self.perfil = json.loads(PERFIL.read_text(encoding="utf-8-sig"))
        self.texto = "Se podria analizar un mecanismo usando un diagrama y registrar observaciones en una tabla."

    def test_hechos_no_mutan_ni_incluyen_identificadores_o_puntajes(self):
        copia = copy.deepcopy(self.perfil)
        texto = json.dumps(prueba.hechos_para_sintesis(self.perfil))
        self.assertEqual(self.perfil, copia)
        self.assertNotIn(self.perfil["id"], texto)
        self.assertNotRegex(texto, r"\d")

    def test_ils_neutro_no_promueve_el_polo_con_mayor_conteo(self):
        hechos = prueba.hechos_para_sintesis(self.perfil)
        self.assertEqual(set(hechos["ils"].values()), {"sin preferencia clara"})

    def test_ils_marcado_conserva_la_direccion_calculada(self):
        self.perfil["ils"].update(activo=1, reflexivo=10)
        hechos = prueba.hechos_para_sintesis(self.perfil)
        self.assertEqual(hechos["ils"]["activo/reflexivo"], "preferencia marcada hacia reflexivo")

    def test_personalidad_conserva_las_preferencias_calculadas(self):
        hechos = prueba.hechos_para_sintesis(self.perfil)
        self.assertEqual(hechos["personalidad"]["extraversion/introversion"], "preferencia hacia introversion")
        self.assertEqual(hechos["personalidad"]["judging/perceptive"], "preferencia hacia judging")

    def test_solo_areas_altas_permiten_ejemplos_especificos(self):
        dominios = prueba.hechos_para_sintesis(self.perfil)["dominios_para_ejemplos"]
        self.assertEqual(dominios, ["Ensenanzas Tecnicas", "Ciencias Experimentales"])
        for area in self.perfil["chaside"].values():
            area.update(interes=5, aptitud=0, total=5)
        self.assertEqual(prueba.hechos_para_sintesis(self.perfil)["dominios_para_ejemplos"], [])

    def test_prompt_nuevo_sin_el_contrato_de_cuatro_secciones(self):
        mensajes = prueba.mensajes_sintesis(prueba.hechos_para_sintesis(self.perfil))
        self.assertNotEqual(mensajes[0]["content"], prueba.it.SYSTEM_E3)
        self.assertNotIn("cuatro secciones", mensajes[0]["content"])
        self.assertNotIn("Puntajes brutos", mensajes[1]["content"])

    def test_identidad_del_control_no_se_apropia_del_gguf_ajustado(self):
        digest = "a" * 64
        base = prueba.identidad_modelo(digest, True)
        ajustado = prueba.identidad_modelo(digest)
        self.assertEqual(base["modelo"], "qwen2.5:1.5b")
        self.assertIsNone(base["gguf_sha256"])
        self.assertEqual(base["gguf_ajustado_referencia_sha256"], digest)
        self.assertEqual(ajustado["gguf_sha256"], digest)
        self.assertNotEqual(base["modelo"], ajustado["modelo"])

    def test_armado_conserva_la_sintesis_sin_sustituirla(self):
        texto = prueba.armar_candidato(self.perfil, self.texto)
        self.assertIn(self.texto, texto)
        self.assertEqual(texto.count(prueba.it.SECCIONES[3]), 1)
        self.assertTrue(prueba.validar_candidato(self.perfil, self.texto)["ok"])

    def test_control_3b_identifica_sus_propios_pesos_y_conserva_la_referencia(self):
        digest = "b" * 64
        datos = prueba.identidad_modelo(digest, control_3b=True)
        self.assertEqual(datos["modelo"], "qwen2.5:3b")
        self.assertEqual(datos["condicion"], "control_3b")
        self.assertIsNone(datos["gguf_sha256"])
        self.assertEqual(datos["gguf_ajustado_referencia_sha256"], digest)

    def test_no_se_pueden_mezclar_dos_controles(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as salida:
            prueba.main(["--control-base", "--control-3b"])
        self.assertEqual(salida.exception.code, 2)
        with self.assertRaises(ValueError):
            prueba.identidad_modelo("b" * 64, True, True)

    def test_rechaza_eco_de_instrucciones(self):
        texto = "Propone actividades o contextos de exploracion compatibles con las lecturas."
        self.assertFalse(prueba.validar_candidato(self.perfil, texto)["ok"])

    def test_rechaza_reclasificaciones_y_salida_vacia(self):
        for texto in ("Todos los ejes son equilibrados.", "Preferencia activa y total 13.", ""):
            self.assertFalse(prueba.validar_candidato(self.perfil, texto)["ok"])

    def test_rechaza_truncamiento_aunque_el_fragmento_sea_admisible(self):
        resultado = prueba.validar_candidato(self.perfil, self.texto, "length")
        self.assertFalse(resultado["ok"])
        self.assertTrue(any("truncada" in e for e in resultado["errores"]))

    def test_solicitud_fija_cpu_y_parametros_de_esta_tarea(self):
        with patch.object(prueba, "Muestreo"), patch.object(prueba, "api_ps", return_value={}), patch.object(prueba.requests, "post") as solicitud:
            solicitud.return_value.json.return_value = {"response": self.texto}
            prueba.inferir("modelo-de-prueba", prueba.mensajes_sintesis({}))
        opciones = solicitud.call_args.kwargs["json"]["options"]
        self.assertEqual((opciones["num_gpu"], opciones["temperature"], opciones["seed"]), (0, 0, 42))
        self.assertEqual(opciones["num_predict"], 220)

    def test_dry_run_no_llama_ollama_ni_consulta_hardware(self):
        with patch.object(prueba, "info_hardware", side_effect=AssertionError("sin hardware")), patch.object(prueba.requests, "post", side_effect=AssertionError("sin Ollama")), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(prueba.main(["--perfil", str(PERFIL), "--dry-run"]), 0)

    def test_control_base_en_dry_run_conserva_los_mismos_hechos_y_prompt(self):
        salidas = []
        for extras in ([], ["--control-base"], ["--control-3b"]):
            buffer = io.StringIO()
            with patch.object(prueba.requests, "get", side_effect=AssertionError("sin Ollama")), contextlib.redirect_stdout(buffer):
                self.assertEqual(prueba.main(["--perfil", str(PERFIL), "--dry-run", *extras]), 0)
            salidas.append(json.loads(buffer.getvalue()))
        self.assertEqual(salidas[0], salidas[1])
        self.assertEqual(salidas[0], salidas[2])

    def test_perfil_real_se_rechaza_antes_de_consultar_hardware_o_modelo(self):
        with patch.object(Path, "read_text", return_value='{"origen": "real"}'), patch.object(prueba, "info_hardware", side_effect=AssertionError("sin hardware")), patch.object(prueba.requests, "post", side_effect=AssertionError("sin modelo")):
            with self.assertRaisesRegex(SystemExit, "solo admite perfiles sinteticos"):
                prueba.main(["--perfil", "perfil-ficticio-solo-para-prueba.json"])


class PruebasRevisionSintesis(unittest.TestCase):
    """Casos ficticios de revision, nunca guardados como mediciones."""

    def setUp(self):
        self.perfil = json.loads(PERFIL.read_text(encoding="utf-8-sig"))
        self.tarea = "Se podria analizar un mecanismo usando un diagrama y registrar observaciones en una tabla."
        self.resumen = "No hay preferencia marcada en los dominios de aprendizaje. "

    def test_permiso_nuevo_conserva_el_rechazo_original(self):
        resultado = revision.validar_revision(self.perfil, self.resumen + self.tarea)
        self.assertTrue(resultado["ok_contenido_parcial"])
        self.assertFalse(resultado["validacion_original_recalculada"]["ok"])
        self.assertTrue(resultado["resumen_ils_compatible_normalizado"])

    def test_variantes_del_resumen_global(self):
        for frase in ("No se detectan preferencias claras en los ejes de aprendizaje. ",
                      "Sin una preferencia marcada en las dimensiones de aprendizaje, ",
                      "No existe una preferencia clara en los estilos de aprendizaje. "):
            with self.subTest(frase=frase):
                self.assertTrue(revision.validar_revision(self.perfil, frase + self.tarea)["ok_contenido_parcial"])

    def test_un_eje_marcado_impide_el_resumen_global(self):
        self.perfil["ils"].update(activo=10, reflexivo=1)
        resultado = revision.validar_revision(self.perfil, self.resumen + self.tarea)
        self.assertFalse(resultado["ok_contenido_parcial"])
        self.assertTrue(resultado["resumen_ils_contradictorio_normalizado"])

    def test_el_permiso_no_se_extiende_a_personalidad(self):
        texto = "No hay preferencia marcada en personalidad. " + self.tarea
        resultado = revision.validar_revision(self.perfil, texto)
        self.assertFalse(resultado["ok_contenido_parcial"])
        self.assertIn(revision.ERROR_RECLASIFICACION, resultado["errores"])

    def test_una_preferencia_positiva_inventada_sigue_rechazada(self):
        resultado = revision.validar_revision(self.perfil, "Preferencia activa. " + self.tarea)
        self.assertFalse(resultado["ok_contenido_parcial"])
        self.assertIn(revision.ERROR_RECLASIFICACION, resultado["errores"])

    def test_cifras_escalas_y_carreras_no_quedan_ocultas(self):
        for extra in ("El total es 13.", "Se usa escala 1.0-5.0.", "Se recomienda una carrera."):
            with self.subTest(extra=extra):
                texto = self.resumen.rstrip(". ") + ", " + self.tarea.rstrip(". ") + "; " + extra
                resultado = revision.validar_revision(self.perfil, texto)
                self.assertFalse(resultado["ok_contenido_parcial"])
                self.assertIn(revision.ERROR_RECLASIFICACION, resultado["errores"])

    def test_una_negacion_externa_no_se_interpreta_como_resumen_verdadero(self):
        texto = "No es cierto que " + self.resumen.lower() + self.tarea
        resultado = revision.validar_revision(self.perfil, texto)
        self.assertFalse(resultado["ok_contenido_parcial"])
        self.assertTrue(resultado["resumen_ils_inconcluso_normalizado"])

    def test_una_excepcion_impide_aprobar_el_alcance(self):
        texto = self.resumen.rstrip(". ") + ", excepto en un eje. " + self.tarea
        resultado = revision.validar_revision(self.perfil, texto)
        self.assertFalse(resultado["ok_contenido_parcial"])
        self.assertTrue(resultado["resumen_ils_inconcluso_normalizado"])

    def test_un_resumen_sin_propuesta_no_basta(self):
        resultado = revision.validar_revision(self.perfil, self.resumen)
        self.assertFalse(resultado["ok_contenido_parcial"])
        self.assertFalse(resultado["actividad_reconocida"])
        self.assertFalse(resultado["material_reconocido"])

    def test_un_material_sin_accion_no_basta(self):
        resultado = revision.validar_revision(self.perfil, self.resumen + "Hay un diagrama.")
        self.assertFalse(resultado["ok_contenido_parcial"])

    def test_una_accion_negada_no_cuenta_como_propuesta(self):
        resultado = revision.validar_revision(self.perfil, self.resumen + "No analizar un diagrama.")
        self.assertFalse(resultado["ok_contenido_parcial"])
        self.assertFalse(resultado["actividad_reconocida"])

    def test_no_se_relaja_el_limite_de_frases(self):
        texto = self.resumen + self.tarea + " Se podria comparar un esquema."
        resultado = revision.validar_revision(self.perfil, texto)
        self.assertFalse(resultado["ok_contenido_parcial"])
        self.assertTrue(any("se requieren" in e for e in resultado["errores"]))

    def test_no_se_relaja_el_limite_de_palabras_al_revisar_una_clausula(self):
        texto = self.resumen.rstrip(". ") + ", " + "contexto " * 65 + self.tarea
        self.assertGreater(len(texto.split()), 80)
        self.assertLessEqual(len(("contexto " * 65 + self.tarea).split()), 80)
        resultado = revision.validar_revision(self.perfil, texto)
        self.assertFalse(resultado["ok_contenido_parcial"])
        self.assertTrue(any("se requieren" in e for e in resultado["errores"]))

    def test_se_rechaza_contexto_clinico_aunque_el_resumen_ils_sea_cierto(self):
        texto = self.resumen + "Se podria investigar un diagnostico psicologico usando un manual."
        resultado = revision.validar_revision(self.perfil, texto)
        self.assertFalse(resultado["ok_contenido_parcial"])
        self.assertTrue(any("clinico" in e for e in resultado["errores"]))

    def test_el_truncamiento_se_conserva(self):
        resultado = revision.validar_revision(self.perfil, self.resumen + self.tarea, "length")
        self.assertFalse(resultado["ok_contenido_parcial"])
        self.assertTrue(any("truncada" in e for e in resultado["errores"]))

    def test_la_copia_sin_tildes_no_cambia_el_original(self):
        texto = "Se podr" + chr(237) + "a analizar un diagrama."
        original = texto
        derivado = revision.sin_tildes(texto)
        self.assertEqual(texto, original)
        self.assertEqual(derivado, "Se podria analizar un diagrama.")
        self.assertTrue(derivado.isascii())

    def test_perfiles_privados_se_bloquean_antes_de_leerlos(self):
        with patch.object(Path, "read_text", side_effect=AssertionError("no leer")):
            with self.assertRaisesRegex(SystemExit, "rutas de perfiles publicos"):
                revision.perfil_publico(RAIZ / "perfiles/reales/ficticio.json")

    def test_revisar_texto_no_llama_al_modelo(self):
        with patch.object(prueba.requests, "get", side_effect=AssertionError("sin red")), patch.object(prueba.requests, "post", side_effect=AssertionError("sin red")):
            self.assertTrue(revision.validar_revision(self.perfil, self.resumen + self.tarea)["ok_contenido_parcial"])


class PruebasFormularioHumano(unittest.TestCase):
    """Formularios ficticios en memoria; no son revisiones ni firmas reales."""

    def setUp(self):
        self.casos = [{"perfil_id": "ficticio", "contenido_v2": True, "un_parrafo": True}]
        self.formulario = {"revisor": "revisor-ficticio-de-prueba", "fecha_revision": "2026-11-17",
            "rol": "autor_primera_lectura", "confirmo_lectura": True,
            "casos": [{"perfil_id": "ficticio", "criterios": {k: "cumple" for k in humana.CRITERIOS},
                       "observaciones": "Texto ficticio exclusivo de pruebas.", "decision": "aprobar_preliminar"}]}

    def test_una_plantilla_vacia_sigue_pendiente(self):
        resultado = humana.evaluar_formulario({}, self.casos)
        self.assertFalse(resultado["formulario_completo"])
        self.assertFalse(resultado["aprobacion_preliminar_autor"])

    def test_formulario_completo_no_cierra_issues(self):
        resultado = humana.evaluar_formulario(self.formulario, self.casos)
        self.assertTrue(resultado["formulario_completo"])
        self.assertTrue(resultado["aprobacion_preliminar_autor"])
        self.assertFalse(resultado["puede_cerrar_issues"])

    def test_no_se_puede_omitir_un_caso(self):
        self.formulario["casos"] = []
        self.assertFalse(humana.evaluar_formulario(self.formulario, self.casos)["formulario_completo"])

    def test_sin_evidencia_no_hay_aprobacion(self):
        self.formulario["casos"] = []
        resultado = humana.evaluar_formulario(self.formulario, [])
        self.assertFalse(resultado["formulario_completo"])
        self.assertFalse(resultado["aprobacion_preliminar_autor"])

    def test_aprobar_con_un_incumplimiento_es_inconsistente(self):
        self.formulario["casos"][0]["criterios"]["coherencia_sintesis"] = "no_cumple"
        self.assertFalse(humana.evaluar_formulario(self.formulario, self.casos)["formulario_completo"])

    def test_no_se_puede_marcar_un_parrafo_si_hay_varios(self):
        self.casos[0]["un_parrafo"] = False
        resultado = humana.evaluar_formulario(self.formulario, self.casos)
        self.assertFalse(resultado["formulario_completo"])
        self.assertIn("ficticio", resultado["casos_con_hallazgos_automaticos"])

    def test_una_opinion_no_borra_los_hallazgos_automaticos(self):
        self.casos[0]["contenido_v2"] = False
        resultado = humana.evaluar_formulario(self.formulario, self.casos)
        self.assertTrue(resultado["formulario_completo"])
        self.assertIn("ficticio", resultado["casos_con_hallazgos_automaticos"])
        self.assertFalse(resultado["puede_cerrar_issues"])


if __name__ == "__main__":
    unittest.main()
