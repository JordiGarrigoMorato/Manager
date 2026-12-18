import os
from tkinter import messagebox

import customtkinter as ctk

from constantes import MAX_PLANTILLA
from juego import (Juego, hay_partida_guardada, guardar_partida, cargar_partida,
                   ARCHIVO_PARTIDA)
from modelos import calcular_fuerza, fuerza_por_lineas
from calendario import formatear_fecha
from ventanas import (VentanaPlantilla, VentanaProximoPartido, VentanaCalendario,
                      VentanaClasificacion, VentanaFuerzas, VentanaMercado, VentanaOfertas,
                      DialogoCambioClub, DialogoElegirClub)
from ventana_partido import VentanaPartido

COLOR_TARJETA = "#1b2547"
COLOR_TARJETA_HOVER = "#263463"   # color de la tarjeta al pasar el ratón por encima
COLOR_CABECERA = "#2a3a6e"
COLOR_BOTON_OFERTAS = "#2f6b3c"


def crear_tarjeta(padre, titulo, al_pulsar=None):
    # Una tarjeta es un recuadro con una cabecera y un texto que iremos actualizando.
    # Si se le pasa al_pulsar, toda la tarjeta es un botón: al hacer clic se llama a esa función.
    # Devuelve (la tarjeta, el texto del contenido).
    tarjeta = ctk.CTkFrame(padre, fg_color=COLOR_TARJETA, corner_radius=8)
    texto_cabecera = titulo + ("   ▸" if al_pulsar else "")
    cabecera = ctk.CTkLabel(tarjeta, text=texto_cabecera, font=("Arial", 14, "bold"),
                            fg_color=COLOR_CABECERA, corner_radius=6, anchor="w")
    cabecera.pack(fill="x", padx=8, pady=(8, 4))
    contenido = ctk.CTkLabel(tarjeta, text="", font=("Consolas", 13),
                             justify="left", anchor="nw")
    contenido.pack(fill="both", expand=True, padx=12, pady=(4, 10))

    if al_pulsar is not None:
        def al_entrar(evento):
            tarjeta.configure(fg_color=COLOR_TARJETA_HOVER)

        def al_salir(evento):
            # Al pasar de la tarjeta a uno de sus textos también "sale" el ratón,
            # así que solo quitamos el resaltado si el ratón está fuera de la tarjeta.
            x, y = tarjeta.winfo_pointerxy()
            izquierda, arriba = tarjeta.winfo_rootx(), tarjeta.winfo_rooty()
            dentro = (izquierda <= x < izquierda + tarjeta.winfo_width()
                      and arriba <= y < arriba + tarjeta.winfo_height())
            if not dentro:
                tarjeta.configure(fg_color=COLOR_TARJETA)

        for widget in (tarjeta, cabecera, contenido):
            widget.bind("<Button-1>", lambda evento: al_pulsar())
            widget.bind("<Enter>", al_entrar)
            widget.bind("<Leave>", al_salir)
    return tarjeta, contenido


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.juego = Juego()
        self.partida_lista = False   # no se guarda nada hasta que cargues o elijas club
        self.ventanas = {}   # clase de ventana -> ventana abierta (para no abrir dos iguales)
        self.title("Manager de Fútbol")
        self.geometry("1350x820")

        self.cabecera = ctk.CTkLabel(self, text="", font=("Arial", 22, "bold"), anchor="w")
        self.cabecera.pack(fill="x", padx=20, pady=(15, 5))

        # Las tarjetas van en una rejilla de 3 columnas. Pulsando una tarjeta se abre su ventana.
        rejilla = ctk.CTkFrame(self, fg_color="transparent")
        rejilla.pack(fill="both", expand=True, padx=15, pady=5)
        rejilla.grid_columnconfigure((0, 1, 2), weight=1, uniform="columnas")
        rejilla.grid_rowconfigure((0, 1), weight=3)
        rejilla.grid_rowconfigure(2, weight=2)

        tarjeta, self.txt_partido = crear_tarjeta(
            rejilla, "PRÓXIMO PARTIDO", lambda: self.abrir(VentanaProximoPartido))
        tarjeta.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")

        tarjeta, self.txt_equipo = crear_tarjeta(
            rejilla, "MI EQUIPO", lambda: self.abrir(VentanaPlantilla))
        tarjeta.grid(row=0, column=1, padx=8, pady=8, sticky="nsew")

        tarjeta, self.txt_mercado = crear_tarjeta(
            rejilla, "MERCADO", lambda: self.abrir(VentanaMercado))
        tarjeta.grid(row=0, column=2, padx=8, pady=8, sticky="nsew")

        tarjeta, self.txt_clasificacion = crear_tarjeta(
            rejilla, "CLASIFICACIÓN", lambda: self.abrir(VentanaClasificacion))
        tarjeta.grid(row=1, column=0, padx=8, pady=8, sticky="nsew")

        tarjeta, self.txt_calendario = crear_tarjeta(
            rejilla, "CALENDARIO", lambda: self.abrir(VentanaCalendario))
        tarjeta.grid(row=1, column=1, padx=8, pady=8, sticky="nsew")

        tarjeta, self.txt_fuerzas = crear_tarjeta(
            rejilla, "FUERZA DE LOS EQUIPOS", lambda: self.abrir(VentanaFuerzas))
        tarjeta.grid(row=1, column=2, padx=8, pady=8, sticky="nsew")

        tarjeta, self.txt_noticias = crear_tarjeta(rejilla, "ÚLTIMAS NOTICIAS")
        tarjeta.grid(row=2, column=0, columnspan=3, padx=8, pady=8, sticky="nsew")

        # Barra de abajo: avanzar día y salir
        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=20, pady=(5, 15))
        barra.grid_columnconfigure(0, weight=1)
        self.boton = ctk.CTkButton(barra, text="Avanzar día ▶", height=45,
                                   font=("Arial", 16, "bold"), command=self.al_pulsar_boton)
        self.boton.grid(row=0, column=0, sticky="ew")
        # El botón no cambia de color al pasar el ratón para que el punto rojo, que lleva
        # el mismo color de fondo, siempre case con él y parezca no tener fondo.
        self.boton_ofertas = ctk.CTkButton(
            barra, text="Ofertas (0)", width=150, height=45, font=("Arial", 16, "bold"),
            fg_color=COLOR_BOTON_OFERTAS, hover_color=COLOR_BOTON_OFERTAS,
            command=lambda: self.abrir(VentanaOfertas))
        self.boton_ofertas.grid(row=0, column=1, padx=(10, 0))
        # Punto rojo: sale en la esquina del botón cuando una oferta está a punto de caducar
        self.punto_rojo = ctk.CTkLabel(barra, text="●", text_color="#ff2d2d", fg_color=COLOR_BOTON_OFERTAS,
                                       font=("Arial", 14), width=16, height=20)
        self.punto_rojo.bind("<Button-1>", lambda evento: self.abrir(VentanaOfertas))
        ctk.CTkButton(barra, text="Salir", width=110, height=45, font=("Arial", 16, "bold"),
                      fg_color="#8b2e2e", hover_color="#a33a3a",
                      command=self.salir).grid(row=0, column=2, padx=(10, 0))

        self.actualizar()
        self.protocol("WM_DELETE_WINDOW", self.salir)   # la X de la ventana también guarda
        # Al arrancar: continuar la partida guardada o empezar una nueva
        self.after(400, self.inicio)

    # ---------- Guardar y cargar ----------

    def inicio(self):
        if hay_partida_guardada() and messagebox.askyesno(
                "Partida guardada",
                "¿Quieres continuar tu partida?\n\n"
                "Si pulsas No, la partida nueva sustituirá a la guardada.", parent=self):
            try:
                self.juego = cargar_partida()
            except Exception as error:
                # Apartamos el archivo dañado para no machacarlo
                os.replace(ARCHIVO_PARTIDA, ARCHIVO_PARTIDA + ".roto")
                messagebox.showerror("No se pudo cargar", f"{error}", parent=self)
            else:
                self.partida_lista = True
                self.actualizar()
                return
        DialogoElegirClub(self, self.empezar_con_club)

    def guardar(self):
        if not self.partida_lista:
            return
        try:
            guardar_partida(self.juego)
        except Exception as error:
            messagebox.showerror("No se pudo guardar", f"{error}", parent=self)

    def salir(self):
        # A mitad de partido no se guarda: se queda la partida de justo antes de empezarlo
        en_partido = any(isinstance(v, VentanaPartido) and not v.entregado
                         for v in self.winfo_children())
        if not en_partido:
            self.guardar()
        self.destroy()

    def empezar_con_club(self, equipo):
        self.juego.cambiar_club(equipo)
        self.partida_lista = True
        self.actualizar()
        self.guardar()

    # ---------- Abrir las ventanas grandes ----------

    def abrir(self, clase):
        # Si la ventana ya está abierta, la traemos al frente en vez de abrir otra
        ventana = self.ventanas.get(clase)
        if ventana is not None and ventana.winfo_exists():
            ventana.refrescar()
            ventana.lift()
            ventana.focus()
        else:
            self.ventanas[clase] = clase(self)

    # ---------- Qué pasa al pulsar el botón ----------

    def al_pulsar_boton(self):
        if self.juego.temporada_terminada():
            # Fin de temporada: primero se elige club y luego empieza la siguiente
            DialogoCambioClub(self, self.terminar_temporada)
        else:
            partido = self.juego.partido_en_directo()
            if partido is not None:
                # Hoy juega mi equipo: se ve el partido en directo y, al acabar, termina el día
                self.guardar()
                VentanaPartido(self, partido, self.terminar_partido)
            else:
                self.juego.avanzar_dia()
                self.actualizar()
                self.guardar()

    def terminar_partido(self, partido):
        self.juego.avanzar_dia(partido)
        self.actualizar()
        self.guardar()

    def terminar_temporada(self, nuevo_equipo):
        self.juego.terminar_temporada(nuevo_equipo)
        self.actualizar()
        self.guardar()

    # ---------- Redibujar los textos con los datos actuales ----------

    def actualizar(self):
        j = self.juego
        self.cabecera.configure(
            text=f"{j.mi_equipo.nombre} · Temporada {j.temporada} "
                 f"(jornada {j.jornada_actual}/{len(j.calendario)}) · "
                 f"Objetivo: {j.texto_objetivo()}")
        self.boton_ofertas.configure(text=f"Ofertas ({len(j.ofertas_recibidas)})")
        if j.oferta_a_punto_de_acabar():
            self.punto_rojo.place(in_=self.boton_ofertas, relx=1.0, rely=0.0, anchor="ne", x=-8, y=5)
            self.punto_rojo.lift()
        else:
            self.punto_rojo.place_forget()
        self.txt_partido.configure(text=self.texto_proximo_partido())
        self.txt_equipo.configure(text=self.texto_mi_equipo())
        self.txt_mercado.configure(text=self.texto_mercado())
        self.txt_clasificacion.configure(text=self.texto_clasificacion())
        self.txt_calendario.configure(text="\n".join(j.proximos_dias(5)) or "Temporada terminada")
        self.txt_fuerzas.configure(text=self.texto_fuerzas())
        self.txt_noticias.configure(
            text="\n".join(j.noticias) or "Todavía no ha pasado nada. ¡Avanza el primer día!")
        if j.temporada_terminada():
            self.boton.configure(text="Fin de temporada: elegir club y empezar la siguiente ▶")
        elif j.dias[j.dia_actual][1] is None:
            self.boton.configure(text="Día de descanso: avanzar ▶")
        else:
            self.boton.configure(text="Jugar partido ▶")
        # Las ventanas grandes que estén abiertas se redibujan también
        for ventana in list(self.ventanas.values()):
            if ventana.winfo_exists():
                ventana.refrescar()

    def texto_proximo_partido(self):
        proximo = self.juego.proximo_partido()
        if proximo is None:
            return "No quedan partidos esta temporada."
        fecha, jornada, rival, en_casa = proximo
        lineas = fuerza_por_lineas(rival)
        return (f"{rival.nombre}\n"
                f"Jornada {jornada} · {formatear_fecha(fecha)}\n"
                f"Juegas {'en casa' if en_casa else 'fuera'}\n\n"
                f"Fuerza del rival: {calcular_fuerza(rival):.1f}\n"
                f"DEF {lineas['DEF']:.0f}   MED {lineas['MED']:.0f}   DEL {lineas['DEL']:.0f}")

    def texto_mi_equipo(self):
        equipo = self.juego.mi_equipo
        lineas = fuerza_por_lineas(equipo)
        titulares = equipo.alineacion_titular()
        energia = sum(j.energia for j in titulares) / len(titulares)
        sancionados = sum(1 for j in equipo.plantilla if j.sancion > 0)
        return (f"{equipo.formacion} · táctica {equipo.tactica}\n\n"
                f"DEF {lineas['DEF']:.0f}   MED {lineas['MED']:.0f}   DEL {lineas['DEL']:.0f}\n"
                f"Fuerza del once: {calcular_fuerza(equipo):.1f}\n"
                f"Energía del once: {energia:.0f}%\n"
                f"Sancionados: {sancionados}")

    def texto_mercado(self):
        equipo = self.juego.mi_equipo
        mercado = self.juego.mercado
        texto = (f"Presupuesto: {equipo.presupuesto:,}€\n"
                 f"Plantilla: {len(equipo.plantilla)}/{MAX_PLANTILLA}\n"
                 f"{self.juego.texto_ventana_mercado()}\n"
                 f"Jugadores en el mercado: {len(mercado)}")
        if mercado:
            mejor = max(mercado, key=lambda j: j.nivel)
            texto += f"\n\nMejor disponible:\n{mejor.nombre} ({mejor.posicion}) nivel {mejor.nivel}"
        return texto

    def indices_a_mostrar(self, total, mi_indice, cuantos=6):
        # En las tarjetas solo cabe un resumen: los primeros y, si no está entre ellos, tu equipo
        indices = set(range(min(cuantos, total)))
        indices.add(mi_indice)
        return sorted(indices)

    def texto_clasificacion(self):
        tabla = self.juego.clasificacion()
        mi_indice = tabla.index(self.juego.mi_equipo)
        lineas = [f"{'Pos':<5}{'Equipo':<22}{'PJ':>3}{'PTS':>5}{'DG':>5}"]
        anterior = None
        for i in self.indices_a_mostrar(len(tabla), mi_indice):
            if anterior is not None and i > anterior + 1:
                lineas.append("  ...")
            equipo = tabla[i]
            dg = equipo.goles_favor - equipo.goles_contra
            marca = "►" if equipo is self.juego.mi_equipo else " "
            lineas.append(f"{marca}{i + 1:<4}{equipo.nombre:<22}{equipo.partidos:>3}"
                          f"{equipo.puntos:>5}{dg:>+5}")
            anterior = i
        return "\n".join(lineas)

    def texto_fuerzas(self):
        ranking = sorted(self.juego.liga, key=calcular_fuerza, reverse=True)
        mi_indice = ranking.index(self.juego.mi_equipo)
        lineas = []
        anterior = None
        for i in self.indices_a_mostrar(len(ranking), mi_indice):
            if anterior is not None and i > anterior + 1:
                lineas.append("  ...")
            equipo = ranking[i]
            marca = "►" if equipo is self.juego.mi_equipo else " "
            lineas.append(f"{marca}{i + 1:>2}. {equipo.nombre:<20}{calcular_fuerza(equipo):>5.1f}")
            anterior = i
        return "\n".join(lineas)


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    app = App()
    app.mainloop()