import math
import random
import tkinter as tk

import customtkinter as ctk

from constantes import MAX_CAMBIOS, VELOCIDAD
from jugada import Jugada, CAMPO_X, CAMPO_Y, MEDIA_PORTERIA, MAX_ACCIONES, potencia_de_arrastre
from partido import (realizar_cambio, fuerza_en_campo,
                     OPCIONES_ATAQUE, OPCIONES_DEFENSA, DESCRIPCION_OPCIONES)

# Tamaño del campo dibujado
ANCHO, ALTO, MARGEN = 760, 480, 14

COLOR_PANEL = "#1b2547"
COLOR_LOCAL = "#1e66d0"
COLOR_VISITANTE = "#c0392b"
COLOR_TEXTO_LOCAL = "#6fa8ff"
COLOR_TEXTO_VISITANTE = "#ff8a7a"
COLORES_CESPED = ("#2e7d32", "#2a7030")
COLORES_EVENTO = {"gol": "#ffd54f", "tarjeta": "#ff8a65", "cambio": "#81d4fa", "info": "#b0bec5",
                  "ocasion": "#c5e1a5", "jugada": "#ce93d8"}

# Segundos reales que dura cada minuto de partido
VELOCIDADES = {"Lento": 0.30, "Normal": VELOCIDAD, "Rápido": 0.04}

# Dónde se colocan las líneas de cada equipo (fracción del ancho; el local ocupa la mitad izquierda)
X_LINEAS = {"POR": 0.07, "DEF": 0.19, "MED": 0.32, "DEL": 0.44}


def color_energia(energia):
    # El borde de cada jugador indica su cansancio
    if energia >= 60:
        return "#66bb6a"
    if energia >= 30:
        return "#ffa726"
    return "#ef5350"


class VentanaPartido(ctk.CTkToplevel):
    # Un partido en directo. Usa el Partido de partido.py minuto a minuto:
    # dibuja el campo, los jugadores, el balón, los eventos y deja hacer cambios en las pausas.
    def __init__(self, app, partido, al_terminar):
        super().__init__(app)
        self.jobs = set()            # tareas programadas con after() (para cancelarlas al cerrar)
        self.partido = partido
        self.partido.interactivo = True   # las ocasiones clave esperan a que decidas
        self.al_terminar = al_terminar
        self.mi_equipo = app.juego.mi_equipo
        self.mi_plantel = partido.p_local if partido.local is self.mi_equipo else partido.p_visitante
        self.ataca_derecha = partido.local is self.mi_equipo   # hacia dónde ataca mi equipo
        self.jugada = None           # la jugada interactiva en curso (o None)
        self.arrastrando = False     # True mientras arrastras para chutar
        self.pausado = False
        self.terminado = False
        self.entregado = False
        self.trabajo_tick = None
        self.bola_x, self.bola_y = ANCHO / 2, ALTO / 2
        self.destino_bola = (ANCHO / 2, ALTO / 2)
        self.mapa_sale = {}
        self.mapa_entra = {}

        self.title(f"{partido.local.nombre} - {partido.visitante.nombre}")
        self.geometry("1180x880")
        self.protocol("WM_DELETE_WINDOW", self.al_cerrar)

        self.construir()
        self.dibujar_jugadores()
        self.refrescar_cambios()
        self.activar_cambios(False)
        self.anadir_evento("info", "¡Empieza el partido!")

        self.programar(150, self.lift)
        self.programar(250, self.hacer_modal)
        self.programar(30, self.animar_bola)
        self.trabajo_tick = self.programar(900, self.tick)

    # ---------- Tareas programadas ----------

    def programar(self, milisegundos, funcion):
        def ejecutar():
            self.jobs.discard(trabajo)
            funcion()
        trabajo = self.after(milisegundos, ejecutar)
        self.jobs.add(trabajo)
        return trabajo

    def cancelar(self, trabajo):
        if trabajo is not None:
            try:
                self.after_cancel(trabajo)
            except Exception:
                pass
            self.jobs.discard(trabajo)

    def destroy(self):
        for trabajo in list(self.jobs):
            try:
                self.after_cancel(trabajo)
            except Exception:
                pass
        self.jobs.clear()
        super().destroy()

    def hacer_modal(self):
        # Mientras dura el partido no se puede tocar la ventana principal
        try:
            self.grab_set()
        except Exception:
            pass

    # ---------- Construcción de la ventana ----------

    def construir(self):
        p = self.partido
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Marcador
        marcador = ctk.CTkFrame(self, fg_color=COLOR_PANEL)
        marcador.grid(row=0, column=0, columnspan=2, sticky="ew", padx=15, pady=(12, 6))
        marcador.grid_columnconfigure((0, 2), weight=1, uniform="lados")
        nombre_local = p.local.nombre + (" ★" if p.local is self.mi_equipo else "")
        nombre_visitante = p.visitante.nombre + (" ★" if p.visitante is self.mi_equipo else "")
        ctk.CTkLabel(marcador, text=nombre_local, font=("Arial", 22, "bold"),
                     text_color=COLOR_TEXTO_LOCAL).grid(row=0, column=0, pady=10)
        self.lbl_marcador = ctk.CTkLabel(marcador, text="0 - 0", font=("Arial", 44, "bold"))
        self.lbl_marcador.grid(row=0, column=1, padx=30)
        ctk.CTkLabel(marcador, text=nombre_visitante, font=("Arial", 22, "bold"),
                     text_color=COLOR_TEXTO_VISITANTE).grid(row=0, column=2, pady=10)
        self.lbl_tiempo = ctk.CTkLabel(marcador, text="Min 0' · Primera parte", font=("Arial", 14))
        self.lbl_tiempo.grid(row=1, column=0, columnspan=3)
        self.barra = ctk.CTkProgressBar(marcador, width=500)
        self.barra.set(0)
        self.barra.grid(row=2, column=0, columnspan=3, pady=(2, 10))

        # Campo
        self.campo = tk.Canvas(self, width=ANCHO, height=ALTO, bg=COLORES_CESPED[0],
                               highlightthickness=0)
        self.campo.grid(row=1, column=0, padx=(15, 8), pady=6, sticky="n")
        self.dibujar_campo()
        self.campo.bind("<Motion>", self.al_mover_raton)
        self.campo.bind("<ButtonPress-1>", self.al_pulsar_raton)
        self.campo.bind("<B1-Motion>", self.al_arrastrar_raton)
        self.campo.bind("<ButtonRelease-1>", self.al_soltar_raton)

        # Panel derecho: eventos y cambios
        derecha = ctk.CTkFrame(self, fg_color="transparent")
        derecha.grid(row=1, column=1, sticky="nsew", padx=(8, 15), pady=6)
        derecha.grid_columnconfigure(0, weight=1)
        derecha.grid_rowconfigure(0, weight=1)

        self.eventos = ctk.CTkTextbox(derecha, width=320, font=("Consolas", 13), wrap="word")
        self.eventos.grid(row=0, column=0, sticky="nsew")
        for tipo, color in COLORES_EVENTO.items():
            self.eventos.tag_config(tipo, foreground=color)
        self.eventos.configure(state="disabled")

        cambios = ctk.CTkFrame(derecha, fg_color=COLOR_PANEL)
        cambios.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self.lbl_cambios = ctk.CTkLabel(cambios, text="", font=("Arial", 14, "bold"))
        self.lbl_cambios.pack(pady=(10, 4))
        ctk.CTkLabel(cambios, text="Sale del campo:", anchor="w").pack(fill="x", padx=12)
        self.menu_sale = ctk.CTkOptionMenu(cambios, values=["-"], width=290)
        self.menu_sale.pack(padx=12, pady=(0, 6))
        ctk.CTkLabel(cambios, text="Entra desde el banquillo:", anchor="w").pack(fill="x", padx=12)
        self.menu_entra = ctk.CTkOptionMenu(cambios, values=["-"], width=290)
        self.menu_entra.pack(padx=12, pady=(0, 8))
        self.btn_cambio = ctk.CTkButton(cambios, text="Hacer cambio", command=self.hacer_cambio)
        self.btn_cambio.pack(pady=(0, 6))
        self.lbl_aviso = ctk.CTkLabel(cambios, text="", wraplength=290, justify="left")
        self.lbl_aviso.pack(padx=12, pady=(0, 10))

        # Panel de decisión (solo aparece en las ocasiones clave)
        self.marco_decision = ctk.CTkFrame(self, fg_color=COLOR_PANEL)
        self.marco_decision.grid(row=2, column=0, columnspan=2, sticky="ew", padx=15, pady=(6, 0))
        self.marco_decision.grid_columnconfigure((0, 1, 2), weight=1, uniform="opciones")
        self.lbl_pregunta = ctk.CTkLabel(self.marco_decision, text="", font=("Arial", 18, "bold"))
        self.lbl_pregunta.grid(row=0, column=0, columnspan=3, pady=(8, 4))
        self.botones_decision = []
        self.lbl_descripciones = []
        for columna in range(3):
            boton = ctk.CTkButton(self.marco_decision, text="-", height=40, font=("Arial", 15, "bold"))
            boton.grid(row=1, column=columna, padx=10, sticky="ew")
            descripcion = ctk.CTkLabel(self.marco_decision, text="", wraplength=300,
                                       font=("Arial", 12), text_color="#b0bec5")
            descripcion.grid(row=2, column=columna, padx=10, pady=(2, 8))
            self.botones_decision.append(boton)
            self.lbl_descripciones.append(descripcion)
        self.marco_decision.grid_remove()   # oculto hasta que haya una ocasión clave

        # Controles
        controles = ctk.CTkFrame(self, fg_color="transparent")
        controles.grid(row=3, column=0, columnspan=2, sticky="ew", padx=15, pady=(6, 12))
        self.btn_pausa = ctk.CTkButton(controles, text="Pausar", width=130, height=38,
                                       command=self.alternar_pausa)
        self.btn_pausa.pack(side="left", padx=(0, 10))
        ctk.CTkLabel(controles, text="Velocidad:").pack(side="left", padx=(10, 6))
        self.velocidad = ctk.CTkSegmentedButton(controles, values=list(VELOCIDADES))
        self.velocidad.set("Normal")
        self.velocidad.pack(side="left")
        self.btn_terminar = ctk.CTkButton(controles, text="Terminar partido ya", height=38,
                                          fg_color="#3a4a7a", hover_color="#4a5c92",
                                          command=self.terminar_ya)
        self.btn_terminar.pack(side="left", padx=20)
        self.btn_cerrar = ctk.CTkButton(controles, text="Continuar ▶", height=38, width=160,
                                        fg_color="#2f6b3c", hover_color="#3a8249",
                                        state="disabled", command=self.entregar)
        self.btn_cerrar.pack(side="right")

    def dibujar_campo(self):
        c = self.campo
        ancho_util = ANCHO - 2 * MARGEN
        for i in range(10):   # franjas de césped
            c.create_rectangle(MARGEN + i * ancho_util / 10, MARGEN,
                               MARGEN + (i + 1) * ancho_util / 10, ALTO - MARGEN,
                               fill=COLORES_CESPED[i % 2], outline="")
        c.create_rectangle(MARGEN, MARGEN, ANCHO - MARGEN, ALTO - MARGEN, outline="white", width=2)
        c.create_line(ANCHO / 2, MARGEN, ANCHO / 2, ALTO - MARGEN, fill="white", width=2)
        c.create_oval(ANCHO / 2 - 50, ALTO / 2 - 50, ANCHO / 2 + 50, ALTO / 2 + 50,
                      outline="white", width=2)
        for lado in (0, 1):
            x0 = MARGEN if lado == 0 else ANCHO - MARGEN - 110
            c.create_rectangle(x0, ALTO / 2 - 110, x0 + 110, ALTO / 2 + 110, outline="white", width=2)
            xp = MARGEN - 10 if lado == 0 else ANCHO - MARGEN
            c.create_rectangle(xp, ALTO / 2 - 40, xp + 10, ALTO / 2 + 40, outline="white", width=2)
        c.create_oval(self.bola_x - 6, self.bola_y - 6, self.bola_x + 6, self.bola_y + 6,
                      fill="white", outline="black", tags="bola")

    # ---------- Dibujo de jugadores y balón ----------

    def dibujar_jugadores(self):
        c = self.campo
        c.delete("jug")
        p = self.partido
        for plantel, es_local, color in ((p.p_local, True, COLOR_LOCAL),
                                         (p.p_visitante, False, COLOR_VISITANTE)):
            lineas = {"POR": [], "DEF": [], "MED": [], "DEL": []}
            for jugador in plantel.en_campo:
                lineas[jugador.posicion].append(jugador)
            for posicion, jugadores in lineas.items():
                n = len(jugadores)
                for i, jugador in enumerate(jugadores):
                    fraccion = X_LINEAS[posicion] if es_local else 1 - X_LINEAS[posicion]
                    x = MARGEN + fraccion * (ANCHO - 2 * MARGEN)
                    y = MARGEN + (i + 1) / (n + 1) * (ALTO - 2 * MARGEN)
                    c.create_oval(x - 15, y - 15, x + 15, y + 15, fill=color,
                                  outline=color_energia(jugador.energia), width=3, tags="jug")
                    c.create_text(x, y, text=f"{jugador.nivel_efectivo():.0f}", fill="white",
                                  font=("Arial", 9, "bold"), tags="jug")
                    c.create_text(x, y + 25, text=jugador.nombre.split()[-1], fill="white",
                                  font=("Arial", 9), tags="jug")
        c.tag_raise("bola")
        c.tag_raise("aviso")

    def mover_bola(self):
        # El balón tiende hacia la portería del equipo que está dominando
        p = self.partido
        f_local = fuerza_en_campo(p.p_local) + 3
        f_visitante = fuerza_en_campo(p.p_visitante)
        dominio = f_local / (f_local + f_visitante)
        fraccion = 0.5 + (dominio - 0.5) * 3 + random.uniform(-0.3, 0.3)
        fraccion = max(0.1, min(0.9, fraccion))
        x = MARGEN + fraccion * (ANCHO - 2 * MARGEN)
        y = MARGEN + random.uniform(0.15, 0.85) * (ALTO - 2 * MARGEN)
        self.destino_bola = (x, y)

    def animar_bola(self):
        # El balón se desliza suavemente hacia su destino
        destino_x, destino_y = self.destino_bola
        self.bola_x += (destino_x - self.bola_x) * 0.25
        self.bola_y += (destino_y - self.bola_y) * 0.25
        self.campo.coords("bola", self.bola_x - 6, self.bola_y - 6,
                          self.bola_x + 6, self.bola_y + 6)
        self.programar(30, self.animar_bola)

    def celebrar_gol(self, equipo, marco_local):
        self.destino_bola = (ANCHO - MARGEN - 4, ALTO / 2) if marco_local else (MARGEN + 4, ALTO / 2)
        texto = f"¡GOL!\n{equipo.nombre}"
        self.campo.create_text(ANCHO / 2 + 2, ALTO / 2 + 2, text=texto, fill="black",
                               font=("Arial", 40, "bold"), justify="center", tags="aviso")
        self.campo.create_text(ANCHO / 2, ALTO / 2, text=texto, fill="white",
                               font=("Arial", 40, "bold"), justify="center", tags="aviso")
        self.programar(1400, lambda: self.campo.delete("aviso"))

    # ---------- Marcador y eventos ----------

    def actualizar_marcador(self):
        p = self.partido
        self.lbl_marcador.configure(text=f"{p.goles_local} - {p.goles_visitante}")
        if self.terminado:
            parte = "FINAL"
        elif p.minuto <= 45:
            parte = "Primera parte"
        else:
            parte = "Segunda parte"
        self.lbl_tiempo.configure(text=f"Min {p.minuto}' · {parte}")
        self.barra.set(p.minuto / 90)

    def anadir_evento(self, tipo, texto):
        self.eventos.configure(state="normal")
        self.eventos.insert("end", texto.strip() + "\n", tipo)
        self.eventos.configure(state="disabled")
        self.eventos.see("end")

    # ---------- El reloj del partido ----------

    def retardo(self):
        return int(VELOCIDADES[self.velocidad.get()] * 1000)

    def tick(self):
        self.trabajo_tick = None
        if self.terminado or self.pausado:
            return
        self.jugar_minuto(animar=True)
        if self.partido.decision is not None:
            self.pedir_decision()   # el reloj se queda parado hasta que elijas
            return
        self.seguir_tras_minuto()

    def seguir_tras_minuto(self):
        if self.partido.terminado():
            self.acabar()
            return
        if self.partido.es_pausa():
            self.pausar(f"Minuto {self.partido.minuto}: partido en pausa. Puedes hacer cambios.")
            return
        self.trabajo_tick = self.programar(self.retardo(), self.tick)

    # ---------- Ocasiones clave: decide el manager ----------

    def pedir_decision(self):
        d = self.partido.decision
        if d.mi_ataque:
            self.iniciar_jugada(d)   # atacas tú: con el ratón sobre el campo
            return
        for widget in self.botones_decision + self.lbl_descripciones:
            widget.grid()            # defiendes: botones (por ahora)
        opciones = OPCIONES_DEFENSA
        self.lbl_pregunta.configure(text=f"Min {self.partido.minuto}' · {d.pregunta}")
        for boton, descripcion, opcion in zip(self.botones_decision, self.lbl_descripciones, opciones):
            boton.configure(text=opcion, command=lambda o=opcion: self.elegir_opcion(o))
            descripcion.configure(text=DESCRIPCION_OPCIONES[opcion])
        self.btn_pausa.configure(state="disabled")
        self.marco_decision.grid()

    def elegir_opcion(self, opcion):
        if self.partido.decision is None or self.terminado:
            return
        self.marco_decision.grid_remove()
        self.btn_pausa.configure(state="normal")
        self.aplicar_opcion(opcion, animar=True)
        self.seguir_tras_minuto()

    def aplicar_opcion(self, opcion, animar):
        p = self.partido
        goles_antes = (p.goles_local, p.goles_visitante)
        for tipo, texto in p.resolver_decision(opcion):
            self.anadir_evento(tipo, texto)
        self.actualizar_marcador()
        self.dibujar_jugadores()
        if animar:
            self.mover_bola()
            if p.goles_local > goles_antes[0]:
                self.celebrar_gol(p.local, True)
            if p.goles_visitante > goles_antes[1]:
                self.celebrar_gol(p.visitante, False)

    def opcion_por_defecto(self):
        # Si no puedes decidir (terminar el partido ya), se elige la opción segura
        return "Disparar" if self.partido.decision.mi_ataque else "Esperar"

    def jugar_minuto(self, animar):
        p = self.partido
        goles_antes = (p.goles_local, p.goles_visitante)
        for tipo, texto in p.siguiente_minuto():
            self.anadir_evento(tipo, texto)
        self.actualizar_marcador()
        if animar:
            self.dibujar_jugadores()
            self.mover_bola()
            if p.goles_local > goles_antes[0]:
                self.celebrar_gol(p.local, True)
            if p.goles_visitante > goles_antes[1]:
                self.celebrar_gol(p.visitante, False)

    def alternar_pausa(self):
        if self.terminado:
            return
        if self.pausado:
            self.reanudar()
        else:
            self.pausar("Partido en pausa. Puedes hacer cambios.")

    def pausar(self, mensaje):
        self.pausado = True
        self.cancelar(self.trabajo_tick)
        self.trabajo_tick = None
        self.btn_pausa.configure(text="Continuar")
        self.refrescar_cambios()
        self.activar_cambios(True)
        self.lbl_aviso.configure(text=mensaje)

    def reanudar(self):
        self.pausado = False
        self.btn_pausa.configure(text="Pausar")
        self.activar_cambios(False)
        self.lbl_aviso.configure(text="")
        self.trabajo_tick = self.programar(self.retardo(), self.tick)

    def terminar_ya(self):
        # Juega lo que queda de partido de golpe
        if self.terminado:
            return
        self.cancelar(self.trabajo_tick)
        self.trabajo_tick = None
        while not self.partido.terminado() or self.partido.decision is not None:
            if self.partido.decision is not None:
                self.aplicar_opcion(self.opcion_por_defecto(), animar=False)
            else:
                self.jugar_minuto(animar=False)
        self.dibujar_jugadores()
        self.acabar()

    def acabar(self):
        if self.terminado:
            return
        self.terminado = True
        self.pausado = False
        self.limpiar_escena()
        p = self.partido
        for tipo, texto in p.cerrar():
            self.anadir_evento(tipo, texto)
        self.anadir_evento("info", f"FINAL: {p.local.nombre} {p.goles_local} - "
                                   f"{p.goles_visitante} {p.visitante.nombre}")
        self.actualizar_marcador()
        self.dibujar_jugadores()
        self.activar_cambios(False)
        self.btn_pausa.configure(state="disabled")
        self.btn_terminar.configure(state="disabled")
        self.btn_cerrar.configure(state="normal")
        self.lbl_aviso.configure(text="El partido ha terminado.")

    # ---------- Jugada interactiva: atacas tú con el ratón ----------

    def a_pixel(self, x, y):
        # De metros del campo (tu equipo ataca hacia x = 105) a píxeles del dibujo
        u = x / CAMPO_X if self.ataca_derecha else 1 - x / CAMPO_X
        return (MARGEN + u * (ANCHO - 2 * MARGEN),
                MARGEN + y / CAMPO_Y * (ALTO - 2 * MARGEN))

    def a_metros(self, px, py):
        # De píxeles a metros del campo (lo contrario de a_pixel)
        u = (px - MARGEN) / (ANCHO - 2 * MARGEN)
        x = u * CAMPO_X if self.ataca_derecha else (1 - u) * CAMPO_X
        y = (py - MARGEN) / (ALTO - 2 * MARGEN) * CAMPO_Y
        return x, y

    def iniciar_jugada(self, ocasion):
        self.jugada = Jugada(ocasion, self.partido.minuto)
        self.arrastrando = False
        self.btn_pausa.configure(state="disabled")
        for widget in self.botones_decision + self.lbl_descripciones:
            widget.grid_remove()     # en el ataque no hay botones: se juega con el ratón
        self.lbl_pregunta.configure(wraplength=1100)
        self.marco_decision.grid()
        self.campo.delete("jug")     # los 22 jugadores normales se esconden durante la jugada
        self.campo.configure(cursor="tcross")
        self.dibujar_escena()
        self.actualizar_instrucciones()

    def actualizar_instrucciones(self):
        j = self.jugada
        self.lbl_pregunta.configure(
            text=f"Min {self.partido.minuto}' · ¡OCASIÓN CLAVE! Acciones {j.acciones}/{MAX_ACCIONES}\n"
                 f"Clic en un compañero = pase · Clic en el campo = conducir · "
                 f"Arrastra desde tu jugador hacia la portería = chutar")

    def dibujar_muneco(self, figura, color, portador=False):
        c = self.campo
        x, y = self.a_pixel(figura.x, figura.y)
        if portador:
            c.create_oval(x - 20, y + 10, x + 20, y + 25, outline="#ffee58", width=2, tags="esc")
        c.create_oval(x - 11, y + 15, x + 11, y + 22, fill="#1b4d1e", outline="", tags="esc")      # sombra
        c.create_line(x - 4, y + 8, x - 5, y + 19, fill="#eeeeee", width=3, tags="esc")            # piernas
        c.create_line(x + 4, y + 8, x + 5, y + 19, fill="#eeeeee", width=3, tags="esc")
        c.create_oval(x - 9, y - 10, x + 9, y + 9, fill=color, outline="white", tags="esc")        # camiseta
        c.create_oval(x - 6, y - 22, x + 6, y - 10, fill="#f1c27d", outline="", tags="esc")        # cabeza
        c.create_text(x, y - 1, text=f"{figura.jugador.nivel_efectivo():.0f}", fill="white",
                      font=("Arial", 8, "bold"), tags="esc")
        c.create_text(x, y + 30, text=figura.apellido, fill="white", font=("Arial", 9), tags="esc")

    def dibujar_escena(self):
        c = self.campo
        j = self.jugada
        c.delete("esc", "hint")
        mio = COLOR_LOCAL if self.ataca_derecha else COLOR_VISITANTE
        rival = COLOR_VISITANTE if self.ataca_derecha else COLOR_LOCAL
        # La portería a la que atacas, resaltada
        x1, y1 = self.a_pixel(CAMPO_X, CAMPO_Y / 2 - MEDIA_PORTERIA)
        x2, y2 = self.a_pixel(CAMPO_X, CAMPO_Y / 2 + MEDIA_PORTERIA)
        c.create_line(x1, y1, x2, y2, fill="#ffee58", width=6, tags="esc")
        for figura in j.rivales:
            self.dibujar_muneco(figura, rival)
        if j.portero is not None:
            self.dibujar_muneco(j.portero, "#f9a825")
        for figura in j.mios:
            self.dibujar_muneco(figura, mio, portador=figura is j.portador)
        bx, by = self.a_pixel(j.portador.x, j.portador.y)
        self.destino_bola = (bx + 13, by + 17)   # el balón va a los pies del que lo lleva
        c.tag_raise("bola")

    def limpiar_escena(self):
        self.jugada = None
        self.arrastrando = False
        self.campo.delete("esc", "hint", "mira")
        self.campo.configure(cursor="")
        self.marco_decision.grid_remove()

    def companero_en(self, px, py):
        # Devuelve el compañero sobre el que está el ratón (o None)
        for figura in self.jugada.companeros:
            x, y = self.a_pixel(figura.x, figura.y)
            if math.hypot(px - x, py - (y - 4)) <= 24:
                return figura
        return None

    def al_mover_raton(self, evento):
        j = self.jugada
        if j is None or j.terminada or self.arrastrando:
            return
        self.campo.delete("hint")
        objetivo = self.companero_en(evento.x, evento.y)
        if objetivo is None:
            return
        p = j.prob_pase(objetivo)
        color = "#66bb6a" if p >= 0.7 else "#ffa726" if p >= 0.45 else "#ef5350"
        x, y = self.a_pixel(objetivo.x, objetivo.y)
        self.campo.create_oval(x - 22, y - 28, x + 22, y + 24, outline=color, width=3, tags="hint")
        self.campo.create_text(x, y - 40, text=f"Pase {p * 100:.0f}%", fill=color,
                               font=("Arial", 11, "bold"), tags="hint")

    def al_pulsar_raton(self, evento):
        j = self.jugada
        if j is None or j.terminada:
            return
        self.campo.delete("hint")
        x, y = self.a_pixel(j.portador.x, j.portador.y)
        self.arrastrando = math.hypot(evento.x - x, evento.y - (y - 4)) <= 28   # empiezas sobre tu jugador

    def al_arrastrar_raton(self, evento):
        j = self.jugada
        if j is None or j.terminada or not self.arrastrando:
            return
        self.campo.delete("mira")
        x, y = self.a_pixel(j.portador.x, j.portador.y)
        self.campo.create_line(x, y, evento.x, evento.y, fill="#ffee58", width=3, arrow="last", tags="mira")
        mx, my = self.a_metros(evento.x, evento.y)
        dx, dy = mx - j.portador.x, my - j.portador.y
        if dx > 0.5:   # la prolongación punteada muestra por dónde cruzaría la línea de gol
            y_gol = max(0, min(CAMPO_Y, j.portador.y + dy * (CAMPO_X - j.portador.x) / dx))
            gx, gy = self.a_pixel(CAMPO_X, y_gol)
            self.campo.create_line(evento.x, evento.y, gx, gy, fill="white", dash=(4, 4), tags="mira")
        potencia = potencia_de_arrastre(math.hypot(dx, dy))
        self.campo.create_text(evento.x + 30, evento.y - 14, text=f"Potencia {potencia * 100:.0f}%",
                               fill="#ffee58", font=("Arial", 11, "bold"), tags="mira")

    def al_soltar_raton(self, evento):
        j = self.jugada
        if j is None or j.terminada:
            return
        self.campo.delete("mira")
        if self.arrastrando:
            self.arrastrando = False
            x, y = self.a_pixel(j.portador.x, j.portador.y)
            if math.hypot(evento.x - x, evento.y - y) < 30:
                return   # arrastre muy corto: no se chuta
            mx, my = self.a_metros(evento.x, evento.y)
            dx, dy = mx - j.portador.x, my - j.portador.y
            j.chutar(dx, dy, potencia_de_arrastre(math.hypot(dx, dy)))
            self.terminar_jugada(j)
            return
        objetivo = self.companero_en(evento.x, evento.y)
        if objetivo is not None:
            texto = j.pasar(objetivo)
        else:
            mx, my = self.a_metros(evento.x, evento.y)
            texto = j.conducir(mx, my)
        if texto is None:
            return   # clic demasiado cerca del balón: no cuenta
        self.anadir_evento("jugada", texto)
        if j.terminada:
            self.terminar_jugada(j)   # balón perdido
        else:
            self.dibujar_escena()
            self.actualizar_instrucciones()

    def terminar_jugada(self, j):
        # Aplica el resultado al partido y deja un momento el resultado en pantalla
        p = self.partido
        goles_antes = (p.goles_local, p.goles_visitante)
        for tipo, texto in p.cerrar_jugada(j.ocasion, j.resultado, j.tirador, j.asistente, j.texto_final):
            self.anadir_evento(tipo, texto)
        self.actualizar_marcador()
        self.dibujar_escena()
        self.campo.delete("hint")
        if p.goles_local > goles_antes[0]:
            self.celebrar_gol(p.local, True)
        elif p.goles_visitante > goles_antes[1]:
            self.celebrar_gol(p.visitante, False)
        else:
            if j.punto_final is not None:
                self.destino_bola = self.a_pixel(*j.punto_final)
            avisos = {"parada": "¡Parada!", "bloqueo": "¡Bloqueado!", "fuera": "¡Fuera!",
                      "perdida": "Balón perdido"}
            texto = avisos[j.resultado]
            self.campo.create_text(ANCHO / 2 + 2, ALTO / 2 + 2, text=texto, fill="black",
                                   font=("Arial", 36, "bold"), tags="aviso")
            self.campo.create_text(ANCHO / 2, ALTO / 2, text=texto, fill="white",
                                   font=("Arial", 36, "bold"), tags="aviso")
            self.programar(1400, lambda: self.campo.delete("aviso"))
        self.programar(1500, self.cerrar_escena)

    def cerrar_escena(self):
        self.limpiar_escena()
        if self.terminado:
            return
        self.dibujar_jugadores()
        self.btn_pausa.configure(state="normal")
        self.seguir_tras_minuto()

    # ---------- Cambios ----------

    def activar_cambios(self, activo):
        estado = "normal" if activo else "disabled"
        self.menu_sale.configure(state=estado)
        self.menu_entra.configure(state=estado)
        self.btn_cambio.configure(state=estado)

    def refrescar_cambios(self):
        plantel = self.mi_plantel
        self.lbl_cambios.configure(text=f"Cambios: {plantel.cambios}/{MAX_CAMBIOS}")
        self.mapa_sale = {f"{i}. {j.nombre} ({j.posicion}) {j.energia:.0f}%": j
                          for i, j in enumerate(plantel.en_campo, start=1)}
        self.mapa_entra = {f"{i}. {j.nombre} ({j.posicion}) {j.energia:.0f}%": j
                           for i, j in enumerate(plantel.banquillo, start=1)}
        valores_sale = list(self.mapa_sale) or ["-"]
        valores_entra = list(self.mapa_entra) or ["(banquillo vacío)"]
        self.menu_sale.configure(values=valores_sale)
        self.menu_sale.set(valores_sale[0])
        self.menu_entra.configure(values=valores_entra)
        self.menu_entra.set(valores_entra[0])

    def hacer_cambio(self):
        if not self.pausado or self.terminado:
            self.lbl_aviso.configure(text="Pausa el partido para hacer cambios.")
            return
        saliente = self.mapa_sale.get(self.menu_sale.get())
        entrante = self.mapa_entra.get(self.menu_entra.get())
        if saliente is None or entrante is None:
            self.lbl_aviso.configure(text="No hay jugadores para hacer ese cambio.")
            return
        motivo = self.mi_plantel.motivo_no_cambio(saliente, entrante)
        if motivo is not None:
            self.lbl_aviso.configure(text=motivo)
            return
        realizar_cambio(self.mi_plantel, saliente, entrante)
        self.anadir_evento("cambio", f"Min {self.partido.minuto}: cambio en {self.mi_equipo.nombre}: "
                                     f"sale {saliente.nombre}, entra {entrante.nombre}.")
        self.lbl_aviso.configure(text=f"Cambio hecho: sale {saliente.nombre}, entra {entrante.nombre}.")
        self.dibujar_jugadores()
        self.refrescar_cambios()

    # ---------- Cerrar ----------

    def entregar(self):
        # Devuelve el partido terminado a la ventana principal (una sola vez) y cierra
        if self.entregado:
            return
        self.entregado = True
        try:
            self.grab_release()
        except Exception:
            pass
        self.withdraw()
        self.al_terminar(self.partido)
        self.programar(150, self.destroy)

    def al_cerrar(self):
        # Si se cierra a mitad de partido, el resto se juega de golpe para no dejar nada a medias
        if not self.terminado:
            self.terminar_ya()
        self.entregar()