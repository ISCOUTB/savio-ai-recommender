"""Ventana de demostracion del interpretador E3, sin dependencias de interfaz.

Uso desde la raiz: python poc_slm/demo_local.py
Reutiliza la inferencia, los baremos y la auditoria existentes. No escribe
respuestas ni mediciones y no corrige el contenido generado por el modelo.
"""

import argparse
import json
import queue
import sys
import threading
import time
import tkinter as tk
from datetime import datetime, timezone
from pathlib import Path
from tkinter import ttk

import requests

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "poc_slm"))
sys.path.insert(0, str(RAIZ / "benchmarks"))

import interpretador as it  # noqa: E402
from citas_json_e3 import auditar_ampliado  # noqa: E402

MODELO_DEMO = "savio-e3-9ed11dcc"
PERFILES = {
    "Dominante": "ejemplo-perfil-bruto-dominante.json",
    "Brecha de interes y aptitud": "ejemplo-perfil-bruto-brecha.json",
    "Plano": "ejemplo-perfil-bruto-plano.json",
}
AZUL = "#2459d3"
MARINO = "#12233f"
TEXTO = "#24364e"
GRIS = "#61738a"
FONDO = "#edf2f8"
AVISO = "#9a4c08"


def preparar_resultado(perfil, texto, modelo, metricas, procedencia, fecha, truncada=False):
    """Audita la respuesta completa, sin modificarla ni acreditar una aprobacion."""
    publicado = it.agregar_aviso(it.normalizar_secciones(texto))
    return {
        "texto": texto,
        "modelo": modelo,
        "metricas": metricas,
        "procedencia": procedencia,
        "fecha_utc": fecha,
        "truncada": truncada,
        "backend": it.validar_interpretacion(publicado, perfil),
        "auditoria": auditar_ampliado(texto, perfil),
    }


def generar(perfil, modelo):
    inventario = requests.get("http://localhost:11434/api/tags", timeout=10)
    inventario.raise_for_status()
    instalados = [m["name"].removesuffix(":latest") for m in inventario.json().get("models", [])]
    if modelo.removesuffix(":latest") not in instalados:
        raise ValueError(f"El modelo {modelo} no esta instalado en Ollama.")
    datos, latencia = it.generar_interpretacion(it.construir_mensajes(perfil), modelo, it.MAX_TOKENS_SALIDA)
    duracion = datos.get("eval_duration", 0)
    metricas = {
        "latencia_s": latencia,
        "tokens_generados": datos.get("eval_count", 0),
        "tokens_por_s": datos.get("eval_count", 0) * 1e9 / duracion if duracion else 0,
    }
    texto = datos.get("response", "")
    if not texto.strip():
        raise ValueError("Ollama devolvio una respuesta vacia.")
    return preparar_resultado(
        perfil, texto, modelo, metricas, "EN VIVO - respuesta cruda del SLM",
        datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        datos.get("done_reason") == "length",
    )


def cargar_respaldo(perfil, modelo):
    ruta = RAIZ / "salidas" / "e3" / "ajustado" / (perfil["id"] + ".json")
    datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    if datos["id"] != perfil["id"] or datos["modelo"].removesuffix(":latest") != modelo.removesuffix(":latest"):
        raise ValueError("La respuesta guardada no corresponde al perfil y modelo seleccionados.")
    return preparar_resultado(
        perfil, datos["perfil_markdown"], datos["modelo"], datos["metricas"],
        "GUARDADA - texto con postproceso del backend", datos["fecha_utc"],
    )


def informe_auditoria(resultado):
    auditoria = resultado["auditoria"]
    numerica = auditoria["numerica"]
    contradicciones = {k: v for k, v in auditoria["baremos"].items() if v["estado"] == "contradiccion"}
    desconocidos = sum(v["estado"] == "sin_evaluar" for v in auditoria["baremos"].values())
    lineas = [
        "## Control automatico parcial",
        "Estos controles detectan algunos errores; no certifican la calidad integral.",
        "La revision humana sigue pendiente, incluso si no aparecen hallazgos.",
        "",
        f"Campos numericos correctos: {numerica['campos_correctos']}/{numerica['esperados']}.",
        f"Campos omitidos: {len(numerica['faltantes'])}. Citas incorrectas: {len(numerica['errores'])}.",
        f"Items de bandas/polos con contradiccion reconocida: {len(contradicciones)}.",
        f"Items de bandas/polos sin evaluar por el detector: {desconocidos}.",
        "Estructura de cuatro secciones: " + ("reconocida." if auditoria["estructura_ok"] else "incompleta o incorrecta."),
        "Aviso etico en el texto recibido: " + ("reconocido." if auditoria["guardrail_crudo_ok"] else "no reconocido; el backend agrega un aviso."),
        "",
        "## Resultado del control basico del backend",
        "Sin hallazgos basicos. Esto no significa interpretacion correcta." if resultado["backend"]["ok"]
        else "Se detectaron fallos del contrato basico:",
    ]
    lineas += ["- " + e for e in resultado["backend"]["errores"]]
    if resultado["truncada"]:
        lineas += ["", "AVISO: respuesta cortada por el limite de tokens."]
    if auditoria["alerta_revision_profesional_inventada"]:
        lineas += ["", "AVISO: el texto afirma una revision profesional sin evidencia de ella."]
    if numerica["faltantes"]:
        lineas += ["", "## Campos no citados", ", ".join(numerica["faltantes"])]
    for clave, dato in numerica["errores"].items():
        lineas += [f"- {clave}: esperado {dato['esperado']}; citado {dato['citado']}."]
    for clave, dato in contradicciones.items():
        lineas += ["", "## " + clave, "Lectura esperada: " + json.dumps(dato["esperado"], ensure_ascii=True)]
        lineas += ["Texto observado: " + fragmento for fragmento in dato["fragmentos"]]
    for dato in auditoria["direcciones_contradictorias_reconocidas"]:
        lineas += ["", f"Direccion incompatible en {dato['eje']}: esperado {dato['esperado']}; afirmado {dato['afirmado']}.", dato["fragmento"]]
    lineas += ["", "## Procedencia", resultado["procedencia"],
               "La auditoria se recalcula al mostrar el texto. Las mediciones originales se conservan."]
    return "\n".join(lineas)


class Demo(tk.Tk):
    def __init__(self, modelo):
        super().__init__()
        self.title("SAVIO | Demo local de interpretacion")
        self.geometry(f"{min(1260, self.winfo_screenwidth() - 80)}x{min(820, self.winfo_screenheight() - 100)}")
        self.minsize(960, 620)
        self.configure(bg=FONDO)
        self.modelo = modelo
        self.eventos = queue.Queue()
        self.ocupada = False
        self.perfil = None
        self._estilos()
        self._interfaz()
        self._seleccionar()
        self.after(150, self._recibir)

    def _estilos(self):
        estilo = ttk.Style(self)
        estilo.theme_use("clam")
        estilo.configure("TFrame", background=FONDO)
        estilo.configure("TLabel", background=FONDO, foreground=TEXTO, font=("Segoe UI", 10))
        estilo.configure("TButton", font=("Segoe UI", 10), padding=(16, 10), background="white", foreground=TEXTO)
        estilo.configure("Principal.TButton", background=AZUL, foreground="white")
        estilo.map("Principal.TButton", background=[("active", "#1843a8"), ("disabled", "#cad4e4")])
        estilo.configure("TCombobox", padding=8, font=("Segoe UI", 10))
        estilo.configure("TNotebook", background=FONDO, borderwidth=0)
        estilo.configure("TNotebook.Tab", font=("Segoe UI", 10), padding=(15, 10))
        estilo.map("TNotebook.Tab", background=[("selected", "white")], foreground=[("selected", AZUL)])
        estilo.configure("Horizontal.TProgressbar", background=AZUL, troughcolor="#dce5f2", borderwidth=0)

    def _interfaz(self):
        cabecera = tk.Frame(self, bg=MARINO, padx=26, pady=18)
        cabecera.pack(fill="x")
        tk.Label(cabecera, text="SAVIO", bg=MARINO, fg="white", font=("Segoe UI", 24, "bold")).pack(side="left")
        tk.Label(cabecera, text="Interpretacion de perfiles | Demo local", bg=MARINO, fg="#c7d5ec", font=("Segoe UI", 12)).pack(side="left", padx=22)
        tk.Label(cabecera, text="PROTOTIPO EN VALIDACION", bg="#30415c", fg="#ffda96", font=("Segoe UI", 10, "bold"), padx=12, pady=7).pack(side="right")

        controles = ttk.Frame(self, padding=(26, 15))
        controles.pack(fill="x")
        ttk.Label(controles, text="Perfil sintetico", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0, 12))
        self.seleccion = ttk.Combobox(controles, values=list(PERFILES), state="readonly", width=26)
        self.seleccion.current(0)
        self.seleccion.pack(side="left")
        self.seleccion.bind("<<ComboboxSelected>>", self._seleccionar)
        self.boton = ttk.Button(controles, text="Generar en vivo", style="Principal.TButton", command=self._iniciar)
        self.boton.pack(side="left", padx=(18, 10))
        self.respaldo = ttk.Button(controles, text="Ver respuesta guardada", command=self._respaldo)
        self.respaldo.pack(side="left")

        cuerpo = ttk.Frame(self, padding=(26, 0, 26, 12))
        cuerpo.pack(fill="both", expand=True)
        cuerpo.columnconfigure(0, weight=3, uniform="panel")
        cuerpo.columnconfigure(1, weight=6, uniform="panel")
        cuerpo.rowconfigure(1, weight=1)
        ttk.Label(cuerpo, text="1. Entrada del estudiante", font=("Segoe UI", 14, "bold")).grid(row=0, column=0, sticky="w", pady=(4, 12))
        ttk.Label(cuerpo, text="2. Respuesta y comprobacion", font=("Segoe UI", 14, "bold")).grid(row=0, column=1, sticky="w", padx=(18, 0), pady=(4, 12))

        entrada = ttk.Notebook(cuerpo)
        entrada.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        self.entrada = self._texto(entrada, "Puntajes")
        panel_grafico = tk.Frame(entrada, bg="white")
        entrada.add(panel_grafico, text="Totales CHASIDE")
        self.grafico = tk.Canvas(panel_grafico, background="white", highlightthickness=0)
        self.grafico.pack(fill="both", expand=True)
        self.grafico.bind("<Configure>", self._dibujar)

        self.pestanas = ttk.Notebook(cuerpo)
        self.pestanas.grid(row=1, column=1, sticky="nsew", padx=(10, 0))
        self.respuesta = self._texto(self.pestanas, "Respuesta del modelo")
        self.auditoria = self._texto(self.pestanas, "Auditoria parcial")
        self.reglas = self._texto(self.pestanas, "Lectura por reglas")

        pie = ttk.Frame(self, padding=(26, 0, 26, 16))
        pie.pack(fill="x")
        self.estado = ttk.Label(pie, text="", font=("Segoe UI", 11, "bold"), foreground=AZUL)
        self.estado.pack(anchor="w")
        self.metricas = ttk.Label(pie, text="", foreground=GRIS)
        self.metricas.pack(anchor="w", pady=(5, 8))
        self.progreso = ttk.Progressbar(pie, mode="indeterminate")
        self.progreso.pack(fill="x")
        ttk.Label(pie, text="Apoyo experimental generado con IA. No reemplaza al profesional ni constituye un diagnostico psicologico.", foreground=GRIS).pack(anchor="w", pady=(10, 0))

    def _texto(self, padre, titulo):
        marco = tk.Frame(padre, bg="white")
        padre.add(marco, text=titulo)
        texto = tk.Text(marco, wrap="word", font=("Segoe UI", 11), bg="white", fg=TEXTO,
                        relief="flat", padx=18, pady=16, spacing3=7, cursor="arrow", width=25)
        barra = ttk.Scrollbar(marco, command=texto.yview)
        texto.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        texto.pack(fill="both", expand=True)
        texto.tag_configure("titulo", font=("Segoe UI", 12, "bold"), foreground=AZUL, spacing1=10, spacing3=10)
        texto.configure(state="disabled")
        return texto

    def _poner(self, widget, contenido):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        for linea in contenido.splitlines():
            widget.insert("end", linea + "\n", "titulo" if linea.startswith("## ") else ())
        widget.configure(state="disabled")
        widget.yview_moveto(0)

    def _seleccionar(self, _evento=None):
        ruta = RAIZ / "perfiles" / "brutos" / PERFILES[self.seleccion.get()]
        self.perfil = it.cargar_perfil(ruta)
        if self.perfil.get("origen") != "sintetico":
            raise ValueError("La demo solo admite los tres perfiles sinteticos del proyecto.")
        lineas = ["## " + self.perfil["id"], "Datos sinteticos; 37 puntajes nativos."]
        for titulo, campo, pares in (("Estilos de aprendizaje", "ils", it.PARES_ILS), ("Personalidad", "personalidad", it.EJES_PERSONALIDAD)):
            lineas += ["", "## " + titulo]
            lineas += [f"{a}: {self.perfil[campo][a]} / {b}: {self.perfil[campo][b]}" for a, b in pares]
        lineas += ["", "## CHASIDE", "Area: interes / aptitud / total"]
        lineas += [f"{a}: {d['interes']} / {d['aptitud']} / {d['total']}" for a, d in self.perfil["chaside"].items()]
        self._poner(self.entrada, "\n".join(lineas))
        lineas = ["## Lectura calculada por Python", "Referencia determinista con los baremos del proyecto.", "Este texto no lo genera el SLM y no se inserta en su respuesta."]
        filas = it.filas_baremos(self.perfil)
        for titulo, campo in zip(it.SECCIONES[:3], ("ils", "personalidad", "chaside")):
            lineas += ["", titulo] + filas[campo]
        self._poner(self.reglas, "\n".join(lineas))
        self._poner(self.respuesta, "## Listo para la demostracion\nSelecciona Generar en vivo para consultar el modelo local.\n\nVer respuesta guardada muestra un registro anterior con su procedencia y fecha.")
        self._poner(self.auditoria, "La auditoria aparecera cuando se muestre una respuesta.")
        self.estado.configure(text="Listo | " + self.modelo, foreground=AZUL)
        self.metricas.configure(text="Ollama local | CPU solicitada | " + self.perfil["id"])
        self.pestanas.select(0)
        self._dibujar()

    def _dibujar(self, _evento=None):
        if not self.perfil:
            return
        grafico = self.grafico
        grafico.delete("all")
        ancho = max(250, grafico.winfo_width())
        escala = max(80, ancho - 110) / 14
        paso = max(25, min(45, (grafico.winfo_height() - 150) / 7))
        grafico.create_text(20, 30, anchor="w", text="Totales por area", font=("Segoe UI", 13, "bold"), fill=TEXTO)
        grafico.create_text(20, 58, anchor="w", text="Puntajes brutos, de 0 a 14", font=("Segoe UI", 10), fill=GRIS)
        for i, (area, datos) in enumerate(self.perfil["chaside"].items()):
            y = 93 + paso * i
            total = datos["total"]
            grafico.create_text(22, y + 11, text=area, anchor="w", font=("Segoe UI", 11, "bold"), fill=TEXTO)
            grafico.create_rectangle(48, y, 48 + 14 * escala, y + 23, fill=FONDO, outline="")
            grafico.create_rectangle(48, y, 48 + total * escala, y + 23, fill=AZUL, outline="")
            grafico.create_text(58 + 14 * escala, y + 11, text=str(total), anchor="w", font=("Segoe UI", 11, "bold"), fill=TEXTO)
        grafico.create_text(20, 105 + paso * 7, anchor="nw", width=ancho - 40, text="Las barras representan la entrada. La interpretacion del modelo se muestra a la derecha.", font=("Segoe UI", 10), fill=GRIS)

    def _habilitar(self, activa):
        self.ocupada = not activa
        self.boton.configure(state="normal" if activa else "disabled")
        self.respaldo.configure(state="normal" if activa else "disabled")
        self.seleccion.configure(state="readonly" if activa else "disabled")
        if activa:
            self.progreso.stop()
        else:
            self.progreso.start(12)

    def _iniciar(self):
        if self.ocupada:
            return
        self._habilitar(False)
        self.inicio = time.perf_counter()
        self._poner(self.respuesta, "## Generando una respuesta nueva\nEl modelo seleccionado recibe los puntajes originales y genera las cuatro secciones.\n\nEspera a que termine la inferencia en CPU.")
        self._poner(self.auditoria, "La auditoria se ejecutara sobre esta nueva respuesta.")
        self.metricas.configure(text="Ollama local | CPU solicitada | " + self.perfil["id"])
        self.pestanas.select(0)
        perfil = self.perfil

        def trabajo():
            try:
                self.eventos.put(("resultado", generar(perfil, self.modelo)))
            except (Exception, SystemExit) as error:
                self.eventos.put(("error", str(error)))

        threading.Thread(target=trabajo, daemon=True).start()

    def _respaldo(self):
        try:
            self._mostrar(cargar_respaldo(self.perfil, self.modelo))
        except (OSError, ValueError, KeyError) as error:
            self.estado.configure(text="No se pudo leer la respuesta guardada", foreground=AVISO)
            self._poner(self.respuesta, str(error))

    def _mostrar(self, resultado):
        self._poner(self.respuesta, resultado["texto"])
        self._poner(self.auditoria, informe_auditoria(resultado))
        self.estado.configure(text=resultado["procedencia"] + " | Revision humana pendiente", foreground=AVISO)
        medidas = resultado["metricas"]
        self.metricas.configure(text=(f"{resultado['modelo']} | {medidas['latencia_s']:.2f} s | "
            f"{medidas['tokens_generados']} tokens | {medidas['tokens_por_s']:.1f} tokens/s | "
            f"Fecha UTC: {resultado['fecha_utc']}"))
        self.pestanas.select(0)

    def _recibir(self):
        try:
            tipo, dato = self.eventos.get_nowait()
        except queue.Empty:
            if self.ocupada:
                self.estado.configure(text=f"EN VIVO | Generando en CPU... {time.perf_counter() - self.inicio:.0f} s", foreground=AZUL)
        else:
            self._habilitar(True)
            if tipo == "resultado":
                self._mostrar(dato)
            else:
                self.estado.configure(text="No se pudo completar la inferencia", foreground=AVISO)
                self._poner(self.respuesta, "## Error de conexion o generacion\n" + dato + "\n\nComprueba que Ollama este abierto. Puedes usar Ver respuesta guardada como respaldo identificado.")
        self.after(150, self._recibir)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modelo", default=MODELO_DEMO, help="Nombre del modelo ya instalado en Ollama")
    args = parser.parse_args()
    Demo(args.modelo).mainloop()


if __name__ == "__main__":
    main()
