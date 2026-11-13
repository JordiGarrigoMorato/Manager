import random
import time

from constantes import (TACTICAS, AMARILLAS_PARA_SANCION, PROB_AMARILLA, PROB_ROJA,
                        CANSANCIO_PARTIDO, MAX_CAMBIOS, VELOCIDAD, MINUTOS_CAMBIO_IA)
from menus import elegir_jugador

OCASIONES_POR_PARTIDO = 10   # ocasiones de gol de cada equipo en los 90 minutos

# Cuánto "pesa" cada posición al elegir quién protagoniza una ocasión.
# Un número más alto = más probabilidades de que le toque a esa posición.
PESO_ATACANTE = {"POR": 0, "DEF": 1, "MED": 3, "DEL": 6}   # quién dispara
PESO_ASISTENTE = {"POR": 0, "DEF": 1, "MED": 5, "DEL": 3}  # quién da el último pase
PESO_DEFENSOR = {"POR": 0, "DEF": 6, "MED": 2, "DEL": 0.5} # quién intenta frenar la jugada

# Lo que puede decidir el manager en una ocasión clave
OPCIONES_ATAQUE = ["Disparar", "Pase al hueco", "Regate"]
OPCIONES_DEFENSA = ["Esperar", "Presionar", "Falta táctica"]
DESCRIPCION_OPCIONES = {
    "Disparar": "Tiro directo. Seguro, sin riesgo.",
    "Pase al hueco": "Más peligro si sale bien, pero pueden interceptarlo. Depende del asistente.",
    "Regate": "Más peligro si sale bien, pero puedes perder el balón. Depende del atacante.",
    "Esperar": "Mantienes la posición. Sin riesgo.",
    "Presionar": "Puedes cortar la jugada o quedar desbordado. Depende de tu defensa.",
    "Falta táctica": "Cortas la jugada seguro, pero puedes ver una amarilla.",
}
MULT_RIESGO = 2.0            # cuánto sube la probabilidad de gol si sale bien una jugada arriesgada
PROB_AMARILLA_FALTA = 0.4    # probabilidad de ver amarilla al hacer una falta táctica


# ======================================================================
#  LÓGICA DEL PARTIDO (no imprime nada ni pide datos: sirve para consola y para ventanas)
# ======================================================================

def probabilidad_gol(ataque, defensa):
    return min(0.6, 0.15 * (ataque / defensa) ** 3)


class Plantel:
    # Un equipo DURANTE un partido: quién está en el campo, quién en el banquillo...
    def __init__(self, equipo):
        self.equipo = equipo
        self.sancionados = [j for j in equipo.plantilla if j.sancion > 0]  # no juegan este partido
        self.en_campo = equipo.alineacion_titular()
        self.banquillo = [j for j in equipo.plantilla
                          if j not in self.en_campo and j.sancion == 0]
        self.cambios = 0
        self.amarillas_partido = {}   # jugador -> amarillas vistas en ESTE partido

    def motivo_no_cambio(self, saliente, entrante):
        # Devuelve el motivo por el que el cambio NO se puede hacer, o None si es válido
        if self.cambios >= MAX_CAMBIOS:
            return "Ya has hecho todos los cambios permitidos."
        if saliente.posicion == "POR" and entrante.posicion != "POR":
            return "Un portero solo puede ser sustituido por otro portero."
        hay_portero = any(j.posicion == "POR" for j in self.en_campo)
        if entrante.posicion == "POR" and hay_portero and saliente.posicion != "POR":
            return "Ya tienes un portero en el campo."
        return None


def fuerza_en_campo(plantel):
    # Se divide siempre entre 11: con un expulsado en el campo, la fuerza baja sola
    return sum(j.nivel_efectivo() for j in plantel.en_campo) / 11


def sacar_tarjetas(plantel, minuto):
    avisos = []
    for jugador in list(plantel.en_campo):
        expulsado = False
        if random.random() < PROB_ROJA / 90:
            expulsado = True
            avisos.append(f"  Min {minuto}: roja directa para {jugador.nombre} ({plantel.equipo.nombre}). Se pierde el próximo partido.")
        elif random.random() < PROB_AMARILLA / 90:
            vistas = plantel.amarillas_partido.get(jugador, 0) + 1
            plantel.amarillas_partido[jugador] = vistas
            if vistas == 2:
                expulsado = True
                avisos.append(f"  Min {minuto}: doble amarilla y expulsión de {jugador.nombre} ({plantel.equipo.nombre}). Se pierde el próximo partido.")
        if expulsado:
            jugador.sancion = 1
            plantel.en_campo.remove(jugador)
    return avisos


def cerrar_plantel(plantel):
    avisos = []
    # Una sola amarilla en el partido se acumula; dos (expulsión) no
    for jugador, vistas in plantel.amarillas_partido.items():
        if vistas == 1:
            jugador.amarillas += 1
            if jugador.amarillas >= AMARILLAS_PARA_SANCION:
                jugador.sancion = 1
                avisos.append(f"  {jugador.nombre} ({plantel.equipo.nombre}) llega a {AMARILLAS_PARA_SANCION} amarillas. Se pierde el próximo partido.")
    # Los que estaban sancionados cumplen un partido; al cumplir una sanción por amarillas, el contador vuelve a 0
    for jugador in plantel.sancionados:
        jugador.sancion -= 1
        if jugador.sancion == 0 and jugador.amarillas >= AMARILLAS_PARA_SANCION:
            jugador.amarillas = 0
    return avisos


def realizar_cambio(plantel, saliente, entrante):
    plantel.en_campo.remove(saliente)
    plantel.en_campo.append(entrante)
    plantel.banquillo.remove(entrante)
    plantel.cambios += 1


def mejor_cambio(plantel):
    # Busca el cambio que más mejora el nivel efectivo, a igual posición. Solo si mejora al menos 3 puntos.
    mejor = None
    mejora_maxima = 3
    for saliente in plantel.en_campo:
        if saliente.posicion == "POR":
            continue
        for entrante in plantel.banquillo:
            if entrante.posicion != saliente.posicion:
                continue
            mejora = entrante.nivel_efectivo() - saliente.nivel_efectivo()
            if mejora > mejora_maxima:
                mejor = (saliente, entrante)
                mejora_maxima = mejora
    return mejor


def cambios_automaticos(plantel, minuto):
    # Los equipos que no maneja el jugador cambian al más cansado si hay alguien mejor en el banquillo
    avisos = []
    while plantel.cambios < MAX_CAMBIOS:
        cambio = mejor_cambio(plantel)
        if cambio is None:
            break
        saliente, entrante = cambio
        realizar_cambio(plantel, saliente, entrante)
        avisos.append(f"  Min {minuto}: cambio en {plantel.equipo.nombre}: sale {saliente.nombre}, entra {entrante.nombre}.")
    return avisos


# ======================================================================
#  OCASIONES DE GOL (jugadas con protagonistas)
# ======================================================================

def elegir_ponderado(jugadores, pesos):
    # Elige un jugador al azar, pero los de mejor nivel y mejor posición tienen más opciones
    if not jugadores:
        return None
    valores = [pesos[j.posicion] * j.nivel_efectivo() for j in jugadores]
    if sum(valores) == 0:
        return random.choice(jugadores)
    return random.choices(jugadores, weights=valores)[0]


class Ocasion:
    # Una ocasión de gol: quién ataca, quién defiende y qué probabilidad hay de que acabe en gol
    def __init__(self, plantel_ataque, plantel_defensa, p_gol, ataca_local):
        self.plantel_ataque = plantel_ataque
        self.plantel_defensa = plantel_defensa
        self.p_gol = p_gol
        self.ataca_local = ataca_local
        self.atacante = elegir_ponderado(plantel_ataque.en_campo, PESO_ATACANTE)
        self.otros = [j for j in plantel_ataque.en_campo if j is not self.atacante]
        # No todos los goles tienen asistencia: pasa en 7 de cada 10 ocasiones
        self.asistente = elegir_ponderado(self.otros, PESO_ASISTENTE) if random.random() < 0.7 else None
        self.defensor = elegir_ponderado(plantel_defensa.en_campo, PESO_DEFENSOR)
        self.portero = next((j for j in plantel_defensa.en_campo if j.posicion == "POR"), None)
        # Lo que cambia la decisión del manager:
        self.mult_gol = 1.0      # por cuánto se multiplica la probabilidad de gol
        self.cortada = False     # True si la jugada se corta antes de llegar al remate
        self.mi_ataque = False   # True si el que ataca es el equipo del manager
        self.pregunta = ""       # lo que se le pregunta al manager


def nivel_de(jugador):
    return jugador.nivel_efectivo() if jugador is not None else 50


def probabilidad_exito(nivel_propio, nivel_rival):
    # Con el mismo nivel hay un 50 %; ser mejor que el rival sube la probabilidad
    return max(0.15, min(0.85, 0.5 * (nivel_propio / nivel_rival) ** 2))


def dar_amarilla(plantel, jugador, minuto):
    # Devuelve el aviso de la amarilla; si es la segunda del partido, el jugador es expulsado
    vistas = plantel.amarillas_partido.get(jugador, 0) + 1
    plantel.amarillas_partido[jugador] = vistas
    if vistas == 2:
        jugador.sancion = 1
        plantel.en_campo.remove(jugador)
        return f"  Min {minuto}: doble amarilla y expulsión de {jugador.nombre} ({plantel.equipo.nombre}). Se pierde el próximo partido."
    return f"  Min {minuto}: amarilla para {jugador.nombre} ({plantel.equipo.nombre})."


def aplicar_decision(ocasion, opcion, minuto):
    # Cambia la ocasión según lo que haya elegido el manager. Devuelve los eventos (tipo, texto)
    eventos = []
    inicio = f"  Min {minuto}:"
    atacante, defensor = ocasion.atacante, ocasion.defensor
    nombre_defensor = defensor.nombre if defensor is not None else "la defensa"

    if opcion == "Pase al hueco":
        if ocasion.asistente is None:
            ocasion.asistente = elegir_ponderado(ocasion.otros, PESO_ASISTENTE)
        asistente = ocasion.asistente
        if asistente is None:
            return eventos   # no hay a quién pasársela: se queda en un disparo normal
        if random.random() < probabilidad_exito(nivel_de(asistente), nivel_de(defensor)):
            ocasion.mult_gol = MULT_RIESGO
            eventos.append(("jugada", f"{inicio} pase al hueco de {asistente.nombre} para {atacante.nombre}, ¡queda solo ante el portero!"))
        else:
            ocasion.cortada = True
            eventos.append(("jugada", f"{inicio} {nombre_defensor} intercepta el pase de {asistente.nombre}."))

    elif opcion == "Regate":
        ocasion.asistente = None   # el regate es una jugada individual: no hay asistencia
        if random.random() < probabilidad_exito(nivel_de(atacante), nivel_de(defensor)):
            ocasion.mult_gol = MULT_RIESGO
            eventos.append(("jugada", f"{inicio} {atacante.nombre} regatea a {nombre_defensor} y se queda con espacio para rematar."))
        else:
            ocasion.cortada = True
            eventos.append(("jugada", f"{inicio} {nombre_defensor} le quita el balón a {atacante.nombre}."))

    elif opcion == "Presionar":
        if random.random() < probabilidad_exito(nivel_de(defensor), nivel_de(atacante)):
            ocasion.mult_gol = 1 - (MULT_RIESGO - 1) * 0.6   # sale bien: el rival lo tiene mucho más difícil
            eventos.append(("jugada", f"{inicio} {nombre_defensor} presiona a {atacante.nombre} y lo agobia."))
        else:
            ocasion.mult_gol = 1 + (MULT_RIESGO - 1) * 0.6   # sale mal: el rival se zafa y hay peligro
            eventos.append(("jugada", f"{inicio} {atacante.nombre} se zafa de la presión de {nombre_defensor}, ¡peligro!"))

    elif opcion == "Falta táctica":
        ocasion.cortada = True
        eventos.append(("jugada", f"{inicio} {nombre_defensor} corta la jugada con una falta táctica."))
        if defensor is not None and random.random() < PROB_AMARILLA_FALTA:
            eventos.append(("tarjeta", dar_amarilla(ocasion.plantel_defensa, defensor, minuto)))

    return eventos   # "Disparar" y "Esperar" no cambian nada


def resolver_ocasion(ocasion):
    # Decide cómo acaba la ocasión: "gol", "parada", "bloqueo" o "fuera"
    if random.random() < ocasion.p_gol:
        return "gol"
    posibles = ["bloqueo", "fuera"]
    if ocasion.portero is not None:
        posibles.append("parada")
    return random.choice(posibles)


class Partido:
    # Un partido en marcha. Cada llamada a siguiente_minuto() avanza UN minuto y devuelve lo ocurrido.
    def __init__(self, local, visitante, mi_equipo=None):
        self.local = local
        self.visitante = visitante
        self.mi_equipo = mi_equipo
        self.en_directo = local is mi_equipo or visitante is mi_equipo
        self.p_local = Plantel(local)
        self.p_visitante = Plantel(visitante)
        self.goles_local = 0
        self.goles_visitante = 0
        self.minuto = 0
        self.interactivo = False   # la ventana lo pone a True: así las ocasiones clave esperan al manager
        self.decision = None       # la Ocasion que espera una decisión del manager (o None)

    def terminado(self):
        return self.minuto >= 90

    def es_pausa(self):
        return self.minuto in MINUTOS_CAMBIO_IA

    def jugar_ocasion(self, ataca_local, ataque, defensa):
        # Crea UNA ocasión de gol. Si afecta al equipo del manager y la ventana es interactiva,
        # se queda esperando su decisión (self.decision); si no, se juega entera ahora.
        if ataca_local:
            plantel_ataque, plantel_defensa = self.p_local, self.p_visitante
        else:
            plantel_ataque, plantel_defensa = self.p_visitante, self.p_local

        ocasion = Ocasion(plantel_ataque, plantel_defensa, probabilidad_gol(ataque, defensa), ataca_local)

        mio = self.mi_equipo
        if (self.interactivo and self.decision is None
                and (plantel_ataque.equipo is mio or plantel_defensa.equipo is mio)):
            ocasion.mi_ataque = plantel_ataque.equipo is mio
            nombre_defensor = ocasion.defensor.nombre if ocasion.defensor else "la defensa"
            if ocasion.mi_ataque:
                ocasion.pregunta = "¡Ocasión clave! ¿Qué haces?"
                texto = f"  Min {self.minuto}: ¡ocasión clave! {ocasion.atacante.nombre} llega ante {nombre_defensor}."
            else:
                ocasion.pregunta = "¡Peligro! ¿Cómo defiendes?"
                texto = (f"  Min {self.minuto}: ¡peligro! {ocasion.atacante.nombre} "
                         f"({plantel_ataque.equipo.nombre}) llega ante {nombre_defensor}.")
            self.decision = ocasion
            return [("jugada", texto)]

        return self.terminar_ocasion(ocasion)

    def resolver_decision(self, opcion):
        # La ventana llama a esto cuando el manager elige. Devuelve los eventos que ocurren.
        ocasion = self.decision
        self.decision = None
        return self.terminar_ocasion(ocasion, opcion)

    def cerrar_jugada(self, ocasion, resultado, tirador, asistente, texto):
        # La ventana llama a esto cuando acaba una jugada que ha manejado el manager.
        # resultado: "gol", "parada", "bloqueo", "fuera" o "perdida". Devuelve los eventos.
        self.decision = None
        if resultado == "gol":
            if ocasion.ataca_local:
                self.goles_local += 1
            else:
                self.goles_visitante += 1
            equipo = ocasion.plantel_ataque.equipo.nombre
            gol = f"  Min {self.minuto}: ¡GOL de {tirador.nombre} ({equipo})! ({self.goles_local}-{self.goles_visitante})"
            if asistente is not None:
                gol += f" Asistencia de {asistente.nombre}."
            return [("gol", gol)]
        if texto:
            return [("ocasion", texto)]
        return []

    def terminar_ocasion(self, ocasion, opcion=None):
        # Aplica la decisión del manager (si la hay) y resuelve cómo acaba la ocasión
        eventos = []
        if opcion is not None:
            eventos += aplicar_decision(ocasion, opcion, self.minuto)
            if ocasion.cortada:
                return eventos
        ocasion.p_gol = min(0.85, ocasion.p_gol * ocasion.mult_gol)
        resultado = resolver_ocasion(ocasion)

        atacante = ocasion.atacante.nombre
        equipo = ocasion.plantel_ataque.equipo.nombre
        inicio = f"  Min {self.minuto}:"

        if resultado == "gol":
            if ocasion.ataca_local:
                self.goles_local += 1
            else:
                self.goles_visitante += 1
            texto = f"{inicio} ¡GOL de {atacante} ({equipo})! ({self.goles_local}-{self.goles_visitante})"
            if ocasion.asistente is not None:
                texto += f" Asistencia de {ocasion.asistente.nombre}."
            eventos.append(("gol", texto))
        elif resultado == "parada":
            eventos.append(("ocasion", f"{inicio} {atacante} ({equipo}) dispara y {ocasion.portero.nombre} hace una gran parada."))
        elif resultado == "bloqueo":
            defensor = ocasion.defensor.nombre if ocasion.defensor else "un defensa"
            eventos.append(("ocasion", f"{inicio} {atacante} ({equipo}) iba a rematar, pero {defensor} bloquea el disparo."))
        else:
            eventos.append(("ocasion", f"{inicio} {atacante} ({equipo}) dispara y el balón se va fuera."))
        return eventos

    def siguiente_minuto(self):
        self.minuto += 1
        eventos = []   # lista de (tipo, texto); tipo: "gol", "ocasion", "tarjeta" o "cambio"

        # La fuerza de ahora mismo ya tiene en cuenta el cansancio y las expulsiones
        f_local = fuerza_en_campo(self.p_local) + 3  # ventaja de jugar en casa
        f_visitante = fuerza_en_campo(self.p_visitante)

        ataque_local = f_local + TACTICAS[self.local.tactica]["ataque"]
        defensa_local = f_local + TACTICAS[self.local.tactica]["defensa"]
        ataque_visitante = f_visitante + TACTICAS[self.visitante.tactica]["ataque"]
        defensa_visitante = f_visitante + TACTICAS[self.visitante.tactica]["defensa"]

        # Cada minuto puede haber una ocasión de gol para cada equipo.
        # Si la hay, se juega con jugadores concretos y puede acabar en gol o no.
        por_minuto = OCASIONES_POR_PARTIDO / 90
        if random.random() < por_minuto:
            eventos += self.jugar_ocasion(True, ataque_local, defensa_visitante)
        if random.random() < por_minuto:
            eventos += self.jugar_ocasion(False, ataque_visitante, defensa_local)

        # Tarjetas y cansancio: solo se cansan los que están en el campo
        for aviso in sacar_tarjetas(self.p_local, self.minuto) + sacar_tarjetas(self.p_visitante, self.minuto):
            eventos.append(("tarjeta", aviso))
        for plantel in (self.p_local, self.p_visitante):
            for jugador in plantel.en_campo:
                jugador.energia = max(0, jugador.energia - CANSANCIO_PARTIDO / 90)

        # En las pausas, los equipos que no maneja el jugador hacen sus cambios solos
        if self.es_pausa():
            for plantel in (self.p_local, self.p_visitante):
                if plantel.equipo is not self.mi_equipo:
                    for aviso in cambios_automaticos(plantel, self.minuto):
                        eventos.append(("cambio", aviso))

        return eventos

    def cerrar(self):
        # Se llama UNA vez al acabar el partido: aplica amarillas acumuladas y sanciones cumplidas
        eventos = []
        for aviso in cerrar_plantel(self.p_local) + cerrar_plantel(self.p_visitante):
            eventos.append(("tarjeta", aviso))
        return eventos


def simular_rapido(local, visitante):
    # Juega un partido entero de golpe, sin mostrar nada. Devuelve (goles_local, goles_visitante)
    partido = Partido(local, visitante)
    while not partido.terminado():
        partido.siguiente_minuto()
    partido.cerrar()
    return partido.goles_local, partido.goles_visitante


# ======================================================================
#  VERSIÓN DE CONSOLA (la que usa ahora tu juego; las ventanas no la necesitan)
# ======================================================================

def hacer_cambio_manual(plantel):
    if plantel.cambios >= MAX_CAMBIOS:
        print("Ya has hecho todos los cambios permitidos.")
        return
    if not plantel.banquillo:
        print("No tienes jugadores en el banquillo.")
        return
    saliente = elegir_jugador(plantel.en_campo, "¿Quién sale del campo?")
    if saliente is None:
        return
    entrante = elegir_jugador(plantel.banquillo, "¿Quién entra?")
    if entrante is None:
        return
    motivo = plantel.motivo_no_cambio(saliente, entrante)
    if motivo is not None:
        print(motivo)
    else:
        realizar_cambio(plantel, saliente, entrante)
        print(f"Cambio: sale {saliente.nombre}, entra {entrante.nombre}.")


def pausa_partido(plantel, minuto, goles_propios, goles_rival, rival):
    while True:
        print(f"\n--- Minuto {minuto}: {plantel.equipo.nombre} {goles_propios} - {goles_rival} {rival.nombre} ---")
        print("En el campo:")
        for jugador in plantel.en_campo:
            print(f"  {jugador.nombre} ({jugador.posicion}) - Energía: {jugador.energia:.0f}%")
        print(f"Cambios realizados: {plantel.cambios}/{MAX_CAMBIOS}")
        print("1. Hacer un cambio")
        print("2. Seguir jugando")
        opcion = input("Elige una opción: ")
        if opcion == "1":
            hacer_cambio_manual(plantel)
        elif opcion == "2":
            break
        else:
            print("Opción no válida.")


def simular_partido(local, visitante, mi_equipo=None):
    partido = Partido(local, visitante, mi_equipo)
    if partido.en_directo:
        print(f"\n>>> {local.nombre} - {visitante.nombre}: ¡empieza el partido!")

    pendientes = []   # sucesos que se muestran después del marcador
    while not partido.terminado():
        for tipo, texto in partido.siguiente_minuto():
            if partido.en_directo:
                print(texto)
            elif tipo == "tarjeta":
                pendientes.append(texto)

        if partido.es_pausa():
            if local is mi_equipo:
                pausa_partido(partido.p_local, partido.minuto, partido.goles_local, partido.goles_visitante, visitante)
            if visitante is mi_equipo:
                pausa_partido(partido.p_visitante, partido.minuto, partido.goles_visitante, partido.goles_local, local)

        if partido.en_directo:
            time.sleep(VELOCIDAD)

    print(f"{local.nombre} {partido.goles_local} - {partido.goles_visitante} {visitante.nombre}")
    for tipo, texto in partido.cerrar():
        pendientes.append(texto)
    for texto in pendientes:
        print(texto)
    return partido.goles_local, partido.goles_visitante