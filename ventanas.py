from tkinter import messagebox

import customtkinter as ctk

from constantes import FORMACIONES, TACTICAS, MIN_PLANTILLA, MAX_PLANTILLA
from modelos import calcular_fuerza, fuerza_por_lineas, formatear_dinero as dinero
from juego import DIAS_AVISO_OFERTA
from calendario import formatear_fecha

ORDEN = {"POR": 0, "DEF": 1, "MED": 2, "DEL": 3}
COLOR_FILA = "#22305c"
COLOR_SELECCION = "#3b7dd8"
COLOR_VALIDO = "#2f6b3c"
COLOR_APAGADO = "#9aa7d1"


def escribir_texto(caja, texto):
    # Escribe en una caja de texto que el usuario no puede editar
    caja.configure(state="normal")
    caja.delete("1.0", "end")
    caja.insert("1.0", texto)
    caja.configure(state="disabled")


def barra_energia(energia):
    llenos = round(energia / 10)
    return "█" * llenos + "░" * (10 - llenos)


class VentanaBase(ctk.CTkToplevel):
    # Todas las ventanas del menú son una "ventana hija" de la principal.
    # Cada una sabe redibujarse con los datos actuales en refrescar().
    def __init__(self, app, titulo, tamano):
        super().__init__(app)
        self.app = app
        self.juego = app.juego
        self.title(titulo)
        self.geometry(tamano)
        self.after(150, self.lift)

    def refrescar(self):
        pass


# ======================================================================
#  PLANTILLA (titulares, suplentes, energía y cambios)
# ======================================================================

class VentanaPlantilla(VentanaBase):
    def __init__(self, app):
        super().__init__(app, "Plantilla", "900x680")
        self.seleccionado = None   # el titular que se quiere cambiar

        self.cabecera = ctk.CTkLabel(self, text="", font=("Arial", 16, "bold"), anchor="w")
        self.cabecera.pack(fill="x", padx=15, pady=(12, 2))
        ctk.CTkLabel(self, anchor="w", text_color=COLOR_APAGADO,
                     text="Pulsa un titular y después un suplente de su misma posición para cambiarlos."
                     ).pack(fill="x", padx=15)

        self.lista = ctk.CTkScrollableFrame(self)
        self.lista.pack(fill="both", expand=True, padx=15, pady=8)

        self.mensaje = ctk.CTkLabel(self, text="", anchor="w")
        self.mensaje.pack(fill="x", padx=15)
        botones = ctk.CTkFrame(self, fg_color="transparent")
        botones.pack(pady=(4, 12))
        ctk.CTkButton(botones, text="Once automático (los mejores según su energía)",
                      command=self.once_automatico).pack(side="left", padx=6)
        ctk.CTkButton(botones, text="Formación y tácticas",
                      command=lambda: self.app.abrir(VentanaFormacion)).pack(side="left", padx=6)
        self.refrescar()

    def refrescar(self):
        equipo = self.juego.mi_equipo
        titulares = equipo.alineacion_titular()
        suplentes = [j for j in equipo.plantilla if j not in titulares]
        if self.seleccionado not in titulares:
            self.seleccionado = None

        self.cabecera.configure(
            text=f"{equipo.nombre} · {equipo.formacion} · táctica {equipo.tactica} · "
                 f"fuerza del once {calcular_fuerza(equipo):.1f}")

        for widget in self.lista.winfo_children():
            widget.destroy()
        self.titulo_seccion("TITULARES")
        for jugador in sorted(titulares, key=lambda j: ORDEN[j.posicion]):
            self.fila(jugador, es_titular=True)
        self.titulo_seccion("SUPLENTES")
        if not suplentes:
            ctk.CTkLabel(self.lista, text="(no hay suplentes)", text_color=COLOR_APAGADO).pack(anchor="w")
        for jugador in sorted(suplentes, key=lambda j: ORDEN[j.posicion]):
            self.fila(jugador, es_titular=False)

    def titulo_seccion(self, texto):
        ctk.CTkLabel(self.lista, text=texto, font=("Arial", 14, "bold"),
                     anchor="w").pack(fill="x", pady=(8, 2))

    def fila(self, jugador, es_titular):
        texto = (f"{jugador.nombre:<16} {jugador.posicion}  Nivel {jugador.nivel:>2} "
                 f"(rinde {jugador.nivel_efectivo():>4.1f})  "
                 f"[{barra_energia(jugador.energia)}] {jugador.energia:>3.0f}%")
        if jugador.sancion > 0:
            texto += "  SANCIONADO"
        elif jugador.energia < 50:
            texto += "  ¡cansado!"

        if es_titular:
            color = COLOR_SELECCION if jugador is self.seleccionado else COLOR_FILA
            comando = lambda j=jugador: self.elegir_titular(j)
        else:
            sustituto_valido = (self.seleccionado is not None
                                and jugador.posicion == self.seleccionado.posicion
                                and jugador.sancion == 0)
            color = COLOR_VALIDO if sustituto_valido else COLOR_FILA
            comando = lambda j=jugador: self.elegir_suplente(j)

        ctk.CTkButton(self.lista, text=texto, anchor="w", font=("Consolas", 14),
                      fg_color=color, hover_color="#34457f",
                      command=comando).pack(fill="x", pady=2)

    def elegir_titular(self, jugador):
        if jugador is self.seleccionado:
            self.seleccionado = None
            self.mensaje.configure(text="")
        else:
            self.seleccionado = jugador
            self.mensaje.configure(
                text=f"Elige un suplente ({jugador.posicion}) para sustituir a {jugador.nombre}.")
        self.after(150, self.refrescar)

    def elegir_suplente(self, entrante):
        saliente = self.seleccionado
        if saliente is None:
            self.mensaje.configure(text="Primero pulsa el titular que quieres cambiar.")
            return
        if entrante.posicion != saliente.posicion:
            self.mensaje.configure(text=f"Tiene que ser un suplente de la posición {saliente.posicion}.")
            return
        if entrante.sancion > 0:
            self.mensaje.configure(text=f"{entrante.nombre} está sancionado y no puede jugar.")
            return
        equipo = self.juego.mi_equipo
        once = list(equipo.alineacion_titular())
        once[once.index(saliente)] = entrante
        equipo.once_manual = once
        self.seleccionado = None
        self.mensaje.configure(text=f"Ahora {entrante.nombre} es titular y {saliente.nombre} pasa al banquillo.")
        self.after(150, self.app.actualizar)

    def once_automatico(self):
        self.juego.mi_equipo.once_manual = []
        self.seleccionado = None
        self.mensaje.configure(text="El once vuelve a elegirse automáticamente.")
        self.app.actualizar()


# ======================================================================
#  FORMACIÓN Y TÁCTICAS
# ======================================================================

class VentanaFormacion(VentanaBase):
    def __init__(self, app):
        super().__init__(app, "Formación y tácticas", "540x640")

        ctk.CTkLabel(self, text="Formación", font=("Arial", 16, "bold")).pack(pady=(18, 4))
        self.menu_formacion = ctk.CTkOptionMenu(self, values=list(FORMACIONES.keys()),
                                                width=220, command=self.cambiar_formacion)
        self.menu_formacion.pack()

        ctk.CTkLabel(self, text="Táctica", font=("Arial", 16, "bold")).pack(pady=(18, 4))
        self.menu_tactica = ctk.CTkOptionMenu(self, values=list(TACTICAS.keys()),
                                              width=220, command=self.cambiar_tactica)
        self.menu_tactica.pack()
        self.txt_tactica = ctk.CTkLabel(self, text="", text_color=COLOR_APAGADO)
        self.txt_tactica.pack(pady=(4, 0))

        self.mensaje = ctk.CTkLabel(self, text="", text_color=COLOR_APAGADO)
        self.mensaje.pack(pady=(10, 0))

        ctk.CTkLabel(self, text="Once actual", font=("Arial", 16, "bold")).pack(pady=(14, 4))
        self.txt_once = ctk.CTkLabel(self, text="", font=("Consolas", 14), justify="left", anchor="w")
        self.txt_once.pack(padx=25, anchor="w")
        self.refrescar()

    def cambiar_formacion(self, nueva):
        equipo = self.juego.mi_equipo
        if nueva != equipo.formacion:
            equipo.formacion = nueva
            equipo.once_manual = []   # el once manual ya no encaja con la nueva formación
            self.mensaje.configure(text="Formación cambiada. Se ha restablecido el once automático.")
        self.app.actualizar()

    def cambiar_tactica(self, nueva):
        self.juego.mi_equipo.tactica = nueva
        self.mensaje.configure(text=f"Táctica cambiada a {nueva}.")
        self.app.actualizar()

    def refrescar(self):
        equipo = self.juego.mi_equipo
        self.menu_formacion.set(equipo.formacion)
        self.menu_tactica.set(equipo.tactica)
        efecto = TACTICAS[equipo.tactica]
        self.txt_tactica.configure(text=f"Ataque {efecto['ataque']:+d} · Defensa {efecto['defensa']:+d}")

        titulares = equipo.alineacion_titular()
        lineas = []
        for posicion in ["POR", "DEF", "MED", "DEL"]:
            for jugador in titulares:
                if jugador.posicion == posicion:
                    lineas.append(f"{posicion}  {jugador.nombre:<16} rinde {jugador.nivel_efectivo():>4.1f}")
        por_lineas = fuerza_por_lineas(equipo)
        lineas.append("")
        lineas.append(f"DEF {por_lineas['DEF']:.0f}   MED {por_lineas['MED']:.0f}   DEL {por_lineas['DEL']:.0f}")
        lineas.append(f"Fuerza del once: {calcular_fuerza(equipo):.1f}")
        self.txt_once.configure(text="\n".join(lineas))


# ======================================================================
#  PRÓXIMO PARTIDO (el rival y cómo estás tú frente a él)
# ======================================================================

class VentanaProximoPartido(VentanaBase):
    def __init__(self, app):
        super().__init__(app, "Próximo partido", "700x720")
        self.titulo = ctk.CTkLabel(self, text="", font=("Arial", 20, "bold"))
        self.titulo.pack(pady=(18, 2))
        self.subtitulo = ctk.CTkLabel(self, text="", text_color=COLOR_APAGADO)
        self.subtitulo.pack()

        ctk.CTkLabel(self, text="Comparación", font=("Arial", 16, "bold")).pack(pady=(18, 4))
        self.comparacion = ctk.CTkLabel(self, text="", font=("Consolas", 14),
                                        justify="left", anchor="w")
        self.comparacion.pack(padx=30, anchor="w")

        self.titulo_rival = ctk.CTkLabel(self, text="Once del rival", font=("Arial", 16, "bold"))
        self.titulo_rival.pack(pady=(18, 4))
        self.once_rival = ctk.CTkLabel(self, text="", font=("Consolas", 14),
                                       justify="left", anchor="w")
        self.once_rival.pack(padx=30, anchor="w")

        ctk.CTkButton(self, text="Cambiar mi formación y tácticas", height=40,
                      command=lambda: self.app.abrir(VentanaFormacion)).pack(pady=18)
        self.refrescar()

    def refrescar(self):
        proximo = self.juego.proximo_partido()
        if proximo is None:
            self.titulo.configure(text="No quedan partidos esta temporada")
            self.subtitulo.configure(text="")
            self.comparacion.configure(text="")
            self.once_rival.configure(text="")
            return

        fecha, jornada, rival, en_casa = proximo
        mio = self.juego.mi_equipo
        self.titulo.configure(text=f"{mio.nombre} vs {rival.nombre}" if en_casa
                              else f"{rival.nombre} vs {mio.nombre}")
        self.subtitulo.configure(
            text=f"Jornada {jornada} · {formatear_fecha(fecha)} · "
                 f"juegas {'en casa' if en_casa else 'fuera'} (el local tiene +3 de fuerza)")

        mis_lineas = fuerza_por_lineas(mio)
        sus_lineas = fuerza_por_lineas(rival)
        filas = [f"{'':<12}{'TÚ':>15}{'RIVAL':>15}",
                 f"{'Fuerza':<12}{calcular_fuerza(mio):>15.1f}{calcular_fuerza(rival):>15.1f}"]
        for linea in ["DEF", "MED", "DEL"]:
            filas.append(f"{linea:<12}{mis_lineas[linea]:>15.0f}{sus_lineas[linea]:>15.0f}")
        filas.append(f"{'Formación':<12}{mio.formacion:>15}{rival.formacion:>15}")
        filas.append(f"{'Táctica':<12}{mio.tactica:>15}{rival.tactica:>15}")
        self.comparacion.configure(text="\n".join(filas))

        self.titulo_rival.configure(text=f"Once del {rival.nombre}")
        titulares = sorted(rival.alineacion_titular(), key=lambda j: ORDEN[j.posicion])
        self.once_rival.configure(text="\n".join(
            f"{j.posicion}  {j.nombre:<16} rinde {j.nivel_efectivo():>4.1f}" for j in titulares))


# ======================================================================
#  MERCADO DE FICHAJES
# ======================================================================

class VentanaMercado(VentanaBase):
    def __init__(self, app):
        super().__init__(app, "Mercado de fichajes", "1150x680")
        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.cabecera = ctk.CTkLabel(self, text="", font=("Arial", 16, "bold"), anchor="w")
        self.cabecera.grid(row=0, column=0, columnspan=2, sticky="ew", padx=15, pady=(12, 2))

        self.lista_mercado = ctk.CTkScrollableFrame(self, label_text="MERCADO · jugadores disponibles")
        self.lista_mercado.grid(row=1, column=0, sticky="nsew", padx=(15, 7), pady=8)
        self.lista_plantilla = ctk.CTkScrollableFrame(self, label_text="MI PLANTILLA")
        self.lista_plantilla.grid(row=1, column=1, sticky="nsew", padx=(7, 15), pady=8)

        self.mensaje = ctk.CTkLabel(self, text="", anchor="w")
        self.mensaje.grid(row=2, column=0, columnspan=2, sticky="ew", padx=15, pady=(0, 12))
        self.refrescar()

    def refrescar(self):
        equipo = self.juego.mi_equipo
        self.cabecera.configure(
            text=f"{equipo.nombre} · Presupuesto: {equipo.presupuesto:,}€ · "
                 f"Plantilla: {len(equipo.plantilla)}/{MAX_PLANTILLA} (mínimo {MIN_PLANTILLA})")

        for widget in self.lista_mercado.winfo_children():
            widget.destroy()
        for widget in self.lista_plantilla.winfo_children():
            widget.destroy()

        mercado = sorted(self.juego.mercado, key=lambda j: (ORDEN[j.posicion], -j.nivel))
        if not mercado:
            ctk.CTkLabel(self.lista_mercado, text="(no quedan jugadores en el mercado)",
                         text_color=COLOR_APAGADO).pack(anchor="w")
        for jugador in mercado:
            self.fila(self.lista_mercado, jugador, "Fichar",
                      lambda j=jugador: self.comprar(j), jugador.club or "Libre")

        for jugador in sorted(equipo.plantilla, key=lambda j: (ORDEN[j.posicion], -j.nivel)):
            self.fila(self.lista_plantilla, jugador, "Vender",
                      lambda j=jugador: self.vender(j),
                      f"venta directa {dinero(equipo.precio_venta(jugador))}")

    def fila(self, padre, jugador, texto_boton, comando, detalle=""):
        fila = ctk.CTkFrame(padre, fg_color=COLOR_FILA)
        fila.pack(fill="x", pady=2)
        fila.grid_columnconfigure(0, weight=1)
        texto = (f"{jugador.posicion} {jugador.nombre:<15} N{jugador.nivel:>2} "
                 f"{jugador.edad}a {jugador.valor:,}€")
        if detalle:
            texto += f" · {detalle}"
        ctk.CTkLabel(fila, text=texto, font=("Consolas", 12),
                     anchor="w").grid(row=0, column=0, sticky="w", padx=8, pady=6)
        ctk.CTkButton(fila, text=texto_boton, width=70,
                      command=comando).grid(row=0, column=1, padx=8)

    def comprar(self, jugador):
        equipo = self.juego.mi_equipo
        if jugador.valor > equipo.presupuesto:
            self.mensaje.configure(text="No tienes presupuesto suficiente.")
        elif len(equipo.plantilla) >= MAX_PLANTILLA:
            self.mensaje.configure(text="Tu plantilla está llena.")
        else:
            equipo.comprar_jugador(jugador, self.juego.mercado)
            self.mensaje.configure(text=f"Has fichado a {jugador.nombre} por {jugador.valor:,}€.")
            self.after(150, self.app.actualizar)

    def vender(self, jugador):
        equipo = self.juego.mi_equipo
        if len(equipo.plantilla) <= MIN_PLANTILLA:
            self.mensaje.configure(text=f"No puedes vender: necesitas al menos {MIN_PLANTILLA} jugadores.")
            return
        club = self.juego.club_comprador(jugador)
        if club is None:
            self.mensaje.configure(text=f"Ningún club quiere a {jugador.nombre} ahora mismo.")
            return
        precio = equipo.precio_venta(jugador)
        if messagebox.askyesno(
                "Venta directa",
                f"El {club.nombre} paga {dinero(precio)} por {jugador.nombre}, la mitad de su valor.\n\n"
                "Si prefieres más dinero, espera a que llegue una oferta. ¿Vender ahora?", parent=self):
            texto = self.juego.vender_directo(jugador, club)
            self.mensaje.configure(text=texto)
            self.after(150, self.app.actualizar)


# ======================================================================
#  OFERTAS RECIBIDAS POR TUS JUGADORES
# ======================================================================

class VentanaOfertas(VentanaBase):
    def __init__(self, app):
        super().__init__(app, "Ofertas recibidas", "980x480")
        self.cabecera = ctk.CTkLabel(self, text="", font=("Arial", 16, "bold"), anchor="w")
        self.cabecera.pack(fill="x", padx=15, pady=(12, 2))
        ctk.CTkLabel(self, anchor="w", text_color=COLOR_APAGADO,
                     text="Puedes aceptar, rechazar o pedir más con una contraoferta (solo una vez por oferta)."
                     ).pack(fill="x", padx=15)
        self.estado = ctk.CTkLabel(self, text="", anchor="w", font=("Arial", 13, "bold"))
        self.estado.pack(fill="x", padx=15, pady=(4, 0))
        self.lista = ctk.CTkScrollableFrame(self)
        self.lista.pack(fill="both", expand=True, padx=15, pady=8)
        self.mensaje = ctk.CTkLabel(self, text="", anchor="w", wraplength=940, justify="left")
        self.mensaje.pack(fill="x", padx=15, pady=(0, 12))
        self.refrescar()

    def refrescar(self):
        juego = self.juego
        self.cabecera.configure(
            text=f"{juego.mi_equipo.nombre} · Presupuesto: {dinero(juego.mi_equipo.presupuesto)} · "
                 f"Plantilla: {len(juego.mi_equipo.plantilla)}/{MAX_PLANTILLA} (mínimo {MIN_PLANTILLA})")
        self.estado.configure(text=juego.texto_ventana_mercado())
        for widget in self.lista.winfo_children():
            widget.destroy()
        if not juego.ofertas_recibidas:
            ctk.CTkLabel(self.lista, text="(no tienes ofertas ahora mismo)",
                         text_color=COLOR_APAGADO).pack(anchor="w")
        for oferta in juego.ofertas_recibidas:
            self.fila(oferta)

    def fila(self, oferta):
        jugador = oferta.jugador
        dias = max(0, oferta.caduca - self.juego.dia_actual)
        fila = ctk.CTkFrame(self.lista, fg_color=COLOR_FILA)
        fila.pack(fill="x", pady=3)
        fila.grid_columnconfigure(0, weight=1)
        etiqueta = " · OFERTA FINAL" if oferta.contraofertada else ""
        texto = (f"{jugador.posicion} {jugador.nombre} N{jugador.nivel} {jugador.edad}a "
                 f"(valor {dinero(jugador.valor)})\n"
                 f"{oferta.comprador.nombre} ofrece {dinero(oferta.importe)}{etiqueta}\n"
                 f"Fecha límite: {formatear_fecha(self.juego.fecha_limite(oferta))} "
                 f"({'queda 1 día' if dias == 1 else f'quedan {dias} días'})")
        urgente = dias <= DIAS_AVISO_OFERTA
        ctk.CTkLabel(fila, text=texto, font=("Consolas", 12), anchor="w", justify="left",
                     text_color="#ff6b6b" if urgente else None
                     ).grid(row=0, column=0, sticky="w", padx=8, pady=6)
        ctk.CTkButton(fila, text="Aceptar", width=80, fg_color=COLOR_VALIDO,
                      command=lambda o=oferta: self.aceptar(o)).grid(row=0, column=1, padx=4)
        if not oferta.contraofertada:
            ctk.CTkButton(fila, text="Contraoferta", width=100,
                          command=lambda o=oferta: self.contraofertar(o)).grid(row=0, column=2, padx=4)
        ctk.CTkButton(fila, text="Rechazar", width=80, fg_color="#8b2e2e", hover_color="#a33a3a",
                      command=lambda o=oferta: self.rechazar(o)).grid(row=0, column=3, padx=(4, 8))

    def aceptar(self, oferta):
        self.mensaje.configure(text=self.juego.aceptar_oferta(oferta))
        self.app.actualizar()

    def rechazar(self, oferta):
        self.mensaje.configure(text=self.juego.rechazar_oferta(oferta))
        self.app.actualizar()

    def contraofertar(self, oferta):
        DialogoContraoferta(self, oferta, lambda importe: self.enviar_contraoferta(oferta, importe))

    def enviar_contraoferta(self, oferta, importe):
        self.mensaje.configure(text=self.juego.contraofertar(oferta, importe))
        self.app.actualizar()


class DialogoContraoferta(ctk.CTkToplevel):
    # Eliges el precio con dos flechas: de 1M en 1M, o de 50.000 € en 50.000 € si la oferta es menor de 1M
    def __init__(self, ventana, oferta, al_enviar):
        super().__init__(ventana)
        self.al_enviar = al_enviar
        self.title("Contraoferta")
        self.geometry("460x330")
        self.paso = 1_000_000 if oferta.importe >= 1_000_000 else 50_000
        self.minimo = oferta.importe + self.paso
        self.tope = oferta.importe * 3
        self.importe = self.minimo

        ctk.CTkLabel(self, text=f"{oferta.jugador.nombre} ({oferta.jugador.posicion}, nivel {oferta.jugador.nivel})",
                     font=("Arial", 16, "bold")).pack(pady=(18, 2))
        ctk.CTkLabel(self, text=f"{oferta.comprador.nombre} ofrece {dinero(oferta.importe)}\n"
                                f"Su valor de mercado es {dinero(oferta.jugador.valor)}").pack()
        ctk.CTkLabel(self, text="Tu contraoferta", text_color=COLOR_APAGADO).pack(pady=(14, 0))
        self.etiqueta = ctk.CTkLabel(self, text="", font=("Arial", 28, "bold"))
        self.etiqueta.pack()
        flechas = ctk.CTkFrame(self, fg_color="transparent")
        flechas.pack(pady=6)
        # Con jugadores de más de 50M hay también flechas dobles, que mueven 5M de golpe
        self.paso_doble = 5_000_000 if oferta.jugador.valor > 50_000_000 else None
        columna = 0
        self.flechas_abajo, self.flechas_arriba = [], []
        if self.paso_doble:
            boton = ctk.CTkButton(flechas, text="▼▼", width=70, height=40, font=("Arial", 18),
                                  command=lambda: self.mover(-self.paso_doble))
            boton.grid(row=0, column=columna, padx=6)
            self.flechas_abajo.append(boton)
            columna += 1
        boton = ctk.CTkButton(flechas, text="▼", width=70, height=40, font=("Arial", 18),
                              command=lambda: self.mover(-self.paso))
        boton.grid(row=0, column=columna, padx=6)
        self.flechas_abajo.append(boton)
        boton = ctk.CTkButton(flechas, text="▲", width=70, height=40, font=("Arial", 18),
                              command=lambda: self.mover(self.paso))
        boton.grid(row=0, column=columna + 1, padx=6)
        self.flechas_arriba.append(boton)
        if self.paso_doble:
            boton = ctk.CTkButton(flechas, text="▲▲", width=70, height=40, font=("Arial", 18),
                                  command=lambda: self.mover(self.paso_doble))
            boton.grid(row=0, column=columna + 2, padx=6)
            self.flechas_arriba.append(boton)
        texto_paso = f"Cada flecha: {dinero(self.paso)}"
        if self.paso_doble:
            texto_paso += f" (dobles: {dinero(self.paso_doble)})"
        ctk.CTkLabel(self, text=f"{texto_paso} · mínimo: {dinero(self.minimo)}",
                     text_color=COLOR_APAGADO).pack()
        botones = ctk.CTkFrame(self, fg_color="transparent")
        botones.pack(pady=14)
        ctk.CTkButton(botones, text="Enviar contraoferta", width=170, fg_color=COLOR_VALIDO,
                      command=self.enviar).grid(row=0, column=0, padx=6)
        ctk.CTkButton(botones, text="Cancelar", width=110, fg_color="#8b2e2e", hover_color="#a33a3a",
                      command=self.destroy).grid(row=0, column=1, padx=6)
        self.dibujar()
        self.after(150, self.lift)
        self.after(250, self.hacer_modal)

    def hacer_modal(self):
        if self.winfo_exists():
            self.grab_set()

    def mover(self, cambio):
        self.importe = max(self.minimo, min(self.tope, self.importe + cambio))
        self.dibujar()

    def dibujar(self):
        self.etiqueta.configure(text=dinero(self.importe))
        # Las flechas se apagan al llegar al mínimo (la oferta + un paso) o al máximo
        for boton in self.flechas_abajo:
            boton.configure(state="normal" if self.importe > self.minimo else "disabled")
        for boton in self.flechas_arriba:
            boton.configure(state="normal" if self.importe < self.tope else "disabled")

    def enviar(self):
        importe = self.importe
        self.destroy()
        self.al_enviar(importe)


# ======================================================================
#  CALENDARIO, CLASIFICACIÓN Y FUERZA DE LOS EQUIPOS
# ======================================================================

class VentanaCalendario(VentanaBase):
    def __init__(self, app):
        super().__init__(app, "Calendario", "1000x560")
        ctk.CTkLabel(self, text="✔ jugado   ► próximo día   ★ tu partido",
                     anchor="w", text_color=COLOR_APAGADO).pack(fill="x", padx=15, pady=(12, 0))
        self.texto = ctk.CTkTextbox(self, font=("Consolas", 13), wrap="none")
        self.texto.pack(fill="both", expand=True, padx=15, pady=(4, 15))
        self.refrescar()

    def refrescar(self):
        j = self.juego
        lineas = []
        for n, (fecha, idx) in enumerate(j.dias):
            if n < j.dia_actual:
                marca = "✔"
            elif n == j.dia_actual:
                marca = "►"
            else:
                marca = " "
            if idx is None:
                texto = "Descanso (los jugadores recuperan energía)"
            else:
                partes = []
                for local, visitante in j.calendario[idx]:
                    if idx in j.resultados:
                        gl, gv = j.resultados[idx][(local, visitante)]
                        t = f"{local.nombre} {gl}-{gv} {visitante.nombre}"
                    else:
                        t = f"{local.nombre} vs {visitante.nombre}"
                    if j.mi_equipo is local or j.mi_equipo is visitante:
                        t = "★ " + t
                    partes.append(t)
                texto = f"Jornada {idx + 1}: " + " | ".join(partes)
            lineas.append(f" {marca} Día {n + 1:>2} · {formatear_fecha(fecha)} · {texto}")

        self.texto.configure(state="normal")
        self.texto.delete("1.0", "end")
        self.texto.insert("1.0", "\n".join(lineas))
        self.texto.configure(state="disabled")
        self.texto.see(f"{min(j.dia_actual + 1, len(j.dias))}.0")


class VentanaClasificacion(VentanaBase):
    def __init__(self, app):
        super().__init__(app, "Clasificación", "700x680")
        self.cabecera = ctk.CTkLabel(self, text="", font=("Arial", 16, "bold"), anchor="w")
        self.cabecera.pack(fill="x", padx=20, pady=(15, 5))
        self.tabla = ctk.CTkTextbox(self, font=("Consolas", 15), wrap="none")
        self.tabla.pack(fill="both", expand=True, padx=20, pady=(5, 15))
        self.refrescar()

    def refrescar(self):
        j = self.juego
        self.cabecera.configure(text=f"Temporada {j.temporada} · jornada {j.jornada_actual}/{len(j.calendario)}")
        lineas = [f"  {'Pos':<5}{'Equipo':<22}{'PJ':>3}{'PTS':>5}{'GF':>5}{'GC':>5}{'DG':>5}"]
        for posicion, e in enumerate(j.clasificacion(), start=1):
            dg = e.goles_favor - e.goles_contra
            marca = "►" if e is j.mi_equipo else " "
            lineas.append(f"{marca} {posicion:<5}{e.nombre:<22}{e.partidos:>3}{e.puntos:>5}"
                          f"{e.goles_favor:>5}{e.goles_contra:>5}{dg:>+5}")
        escribir_texto(self.tabla, "\n".join(lineas))


class VentanaFuerzas(VentanaBase):
    def __init__(self, app):
        super().__init__(app, "Fuerza de los equipos", "700x680")
        ctk.CTkLabel(self, text="Fuerza de los equipos", font=("Arial", 16, "bold"),
                     anchor="w").pack(fill="x", padx=20, pady=(15, 5))
        self.tabla = ctk.CTkTextbox(self, font=("Consolas", 15), wrap="none")
        self.tabla.pack(fill="both", expand=True, padx=20, pady=(5, 15))
        self.refrescar()

    def refrescar(self):
        j = self.juego
        ranking = sorted(j.liga, key=calcular_fuerza, reverse=True)
        lineas = []
        for posicion, e in enumerate(ranking, start=1):
            por_lineas = fuerza_por_lineas(e)
            marca = "►" if e is j.mi_equipo else " "
            lineas.append(f"{marca} {posicion:>2}. {e.nombre:<22}{calcular_fuerza(e):>5.1f}   "
                          f"DEF {por_lineas['DEF']:.0f}  MED {por_lineas['MED']:.0f}  DEL {por_lineas['DEL']:.0f}")
        escribir_texto(self.tabla, "\n".join(lineas))


# ======================================================================
#  FIN DE TEMPORADA: CAMBIAR DE CLUB
# ======================================================================

class DialogoCambioClub(ctk.CTkToplevel):
    def __init__(self, app, al_elegir):
        super().__init__(app)
        self.al_elegir = al_elegir
        juego = app.juego
        self.title("Fin de temporada")
        self.geometry("600x620")

        puesto, cumplido, despedido = juego.balance_temporada()
        if despedido:
            titulo = "ESTÁS DESPEDIDO"
        elif cumplido:
            titulo = "OBJETIVO CUMPLIDO"
        else:
            titulo = "OBJETIVO NO CUMPLIDO"
        ctk.CTkLabel(self, text=titulo, font=("Arial", 18, "bold")).pack(pady=(18, 4))
        resumen = (f"Has quedado {puesto}º con el {juego.mi_equipo.nombre}. "
                   f"La directiva pedía {juego.texto_objetivo()}.")
        if cumplido:
            resumen += f"\nSi te quedas, recibes {juego.premio():,}€ extra."
        ctk.CTkLabel(self, text=resumen, wraplength=560).pack(pady=(0, 8))
        if not despedido:
            ctk.CTkButton(self, height=40, fg_color="#3a4a7a", hover_color="#4a5c92",
                          text=f"Quedarme en el {juego.mi_equipo.nombre}",
                          command=lambda: self.elegir(juego.mi_equipo)).pack(fill="x", padx=25, pady=(4, 8))
        ctk.CTkLabel(self, text="Ofertas", font=("Arial", 14, "bold")).pack()
        lista = ctk.CTkScrollableFrame(self)
        lista.pack(fill="both", expand=True, padx=20, pady=(0, 18))
        for equipo in juego.ofertas():
            ctk.CTkButton(
                lista, height=40, anchor="w",
                text=f"{equipo.nombre}  ·  fuerza {calcular_fuerza(equipo):.1f}  ·  "
                     f"presupuesto {equipo.presupuesto:,}€",
                command=lambda e=equipo: self.elegir(e)).pack(fill="x", pady=4)

        self.after(150, self.lift)
        self.after(250, self.hacer_modal)

    def hacer_modal(self):
        try:
            self.grab_set()
        except Exception:
            pass

    def elegir(self, equipo):
        self.withdraw()
        self.al_elegir(equipo)
        self.after(150, self.destroy)


class DialogoElegirClub(ctk.CTkToplevel):
    # Se abre al empezar la partida para elegir con qué club real quieres jugar
    def __init__(self, app, al_elegir):
        super().__init__(app)
        self.al_elegir = al_elegir
        self.title("Elige tu club")
        self.geometry("640x460")

        ctk.CTkLabel(self, text="ELIGE TU CLUB", font=("Arial", 20, "bold")).pack(pady=(18, 4))
        ctk.CTkLabel(self, text="¿A qué equipo quieres entrenar?").pack(pady=(0, 8))
        lista = ctk.CTkScrollableFrame(self)
        lista.pack(fill="both", expand=True, padx=20, pady=(0, 18))
        for equipo in app.juego.liga:
            ctk.CTkButton(
                lista, height=44, anchor="w",
                text=f"{equipo.nombre}  ·  fuerza {calcular_fuerza(equipo):.1f}  ·  "
                     f"presupuesto {equipo.presupuesto:,}€",
                command=lambda e=equipo: self.elegir(e)).pack(fill="x", pady=4)

        self.after(150, self.lift)
        self.after(250, self.hacer_modal)

    def hacer_modal(self):
        try:
            self.grab_set()
        except Exception:
            pass

    def elegir(self, equipo):
        self.withdraw()
        self.al_elegir(equipo)
        self.after(150, self.destroy)