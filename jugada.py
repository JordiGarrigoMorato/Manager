import math
import random

from partido import (nivel_de, probabilidad_exito, elegir_ponderado,
                     PESO_ASISTENTE, PESO_DEFENSOR)

# ======================================================================
#  JUGADA INTERACTIVA DE ATAQUE
#  Aquí NO hay dibujos ni ventanas: solo la lógica. Todo se mide en METROS:
#  el campo mide 105 x 68 y tu equipo ataca siempre hacia x = 105 (la portería rival).
# ======================================================================

CAMPO_X = 105.0          # largo del campo
CAMPO_Y = 68.0           # ancho del campo
CENTRO_Y = CAMPO_Y / 2
MEDIA_PORTERIA = 3.66    # la portería mide 7,32 m: 3,66 a cada lado del centro

MAX_ACCIONES = 5         # pases y conducciones que puedes hacer antes de que la defensa se cierre
PASO_MAX = 12.0          # lo máximo que avanzas conduciendo en una acción (metros)
RADIO_DUELO = 3.0        # si un rival está más cerca que esto de tu camino, hay duelo
RADIO_PASE = 4.0         # un rival a menos de esto de la línea de pase puede interceptar
CALIDAD_CHUTE = 0.9      # sube este número para que entren más chutes
CAIDA_DISTANCIA = 16.0   # súbelo para que se marque más desde lejos
ARRASTRE_MAX = 20.0      # un arrastre de 20 m (o más) es un chute a máxima potencia


def potencia_de_arrastre(longitud):
    # Cuanto más largo arrastras, más fuerte chutas (entre 25 % y 100 %)
    return max(0.25, min(1.0, longitud / ARRASTRE_MAX))


def limitar(valor, minimo, maximo):
    return max(minimo, min(maximo, valor))


def distancia_a_segmento(px, py, ax, ay, bx, by):
    # Distancia del punto P al segmento A-B y en qué punto del segmento cae (t: 0 = A, 1 = B)
    dx, dy = bx - ax, by - ay
    largo2 = dx * dx + dy * dy
    if largo2 == 0:
        return math.hypot(px - ax, py - ay), 0.0
    t = limitar(((px - ax) * dx + (py - ay) * dy) / largo2, 0.0, 1.0)
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy)), t


class Figura:
    # Un jugador colocado en el campo durante la jugada
    def __init__(self, jugador, x, y):
        self.jugador = jugador
        self.x = x
        self.y = y

    @property
    def apellido(self):
        return self.jugador.nombre.split()[-1]


class Jugada:
    def __init__(self, ocasion, minuto):
        self.ocasion = ocasion
        self.minuto = minuto
        self.acciones = 0
        self.terminada = False
        self.resultado = None      # "gol", "parada", "bloqueo", "fuera" o "perdida"
        self.texto_final = ""      # lo que se cuenta al acabar (el gol lo cuenta el Partido)
        self.tirador = None
        self.asistente = None      # quien dio el último pase (si lo hubo)
        self.punto_final = None    # dónde acaba el balón (x, y), para dibujarlo

        # Mi equipo: el protagonista de la ocasión lleva el balón y hay hasta 4 compañeros
        self.portador = Figura(ocasion.atacante, 68 + random.uniform(-3, 3), CENTRO_Y + random.uniform(-6, 6))
        candidatos = [j for j in ocasion.otros if j.posicion != "POR"]
        elegidos = []
        if ocasion.asistente is not None and ocasion.asistente in candidatos:
            elegidos.append(ocasion.asistente)
            candidatos.remove(ocasion.asistente)
        while len(elegidos) < 4 and candidatos:
            jugador = elegir_ponderado(candidatos, PESO_ASISTENTE)
            elegidos.append(jugador)
            candidatos.remove(jugador)
        sitios = [(78, 12), (78, 56), (88, 34), (60, 34)]
        random.shuffle(sitios)
        self.mios = [self.portador]
        for jugador, (x, y) in zip(elegidos, sitios):
            self.mios.append(Figura(jugador, x + random.uniform(-2, 2), y + random.uniform(-3, 3)))

        # El rival: 4 jugadores de campo y el portero
        defensas = [j for j in ocasion.plantel_defensa.en_campo if j.posicion != "POR"]
        elegidos = []
        if ocasion.defensor is not None and ocasion.defensor in defensas:
            elegidos.append(ocasion.defensor)
            defensas.remove(ocasion.defensor)
        while len(elegidos) < 4 and defensas:
            jugador = elegir_ponderado(defensas, PESO_DEFENSOR)
            elegidos.append(jugador)
            defensas.remove(jugador)
        sitios = [(74, 34), (80, 24), (80, 44), (90, 34)]
        self.rivales = [Figura(jugador, x + random.uniform(-2, 2), y + random.uniform(-2, 2))
                        for jugador, (x, y) in zip(elegidos, sitios)]
        self.portero = Figura(ocasion.portero, CAMPO_X - 1.5, CENTRO_Y) if ocasion.portero else None

    @property
    def companeros(self):
        return [f for f in self.mios if f is not self.portador]

    # ---------- Ayudas ----------

    def rival_mas_cercano_al_segmento(self, ax, ay, bx, by):
        mejor, mejor_d = None, 999.0
        for rival in self.rivales:
            d, _ = distancia_a_segmento(rival.x, rival.y, ax, ay, bx, by)
            if d < mejor_d:
                mejor, mejor_d = rival, d
        return mejor, mejor_d

    def prob_pase(self, objetivo):
        # Probabilidad de que el pase llegue: los rivales cerca de la línea lo dificultan
        origen = self.portador
        libre = 1.0
        for rival in self.rivales:
            d, _ = distancia_a_segmento(rival.x, rival.y, origen.x, origen.y, objetivo.x, objetivo.y)
            if d < RADIO_PASE:
                intercepta = 0.75 * (1 - d / RADIO_PASE) * nivel_de(rival.jugador) / nivel_de(origen.jugador)
                libre *= 1 - min(0.9, intercepta)
        distancia = math.hypot(objetivo.x - origen.x, objetivo.y - origen.y)
        error = min(0.3, (0.04 + distancia / 400) * 75 / max(40, nivel_de(origen.jugador)))
        return max(0.05, libre * (1 - error))

    def mover_el_resto(self):
        # Después de cada acción, la defensa se acerca y tus compañeros se mueven un poco
        h = self.portador
        presionando = min(self.rivales, key=lambda r: math.hypot(r.x - h.x, r.y - h.y), default=None)
        for rival in self.rivales:
            if rival is presionando:
                objetivo, parar = h, 3.0      # el más cercano te presiona a ti
            else:
                objetivo, parar = min(self.companeros, key=lambda c: math.hypot(c.x - rival.x, c.y - rival.y),
                                      default=h), 3.5   # los demás marcan a un compañero
            dx, dy = objetivo.x - rival.x, objetivo.y - rival.y
            dist = math.hypot(dx, dy)
            if dist > parar:
                paso = min(5.0, dist - parar)
                rival.x += dx / dist * paso
                rival.y += dy / dist * paso
        for compañero in self.companeros:
            compañero.x = limitar(compañero.x + random.uniform(0, 2.5), 40, 96)
            compañero.y = limitar(compañero.y + random.uniform(-3, 3), 3, 65)
        if self.portero is not None:
            self.portero.y = CENTRO_Y + limitar((h.y - CENTRO_Y) * 0.25, -5, 5)

    def perder_balon(self, texto, x, y):
        self.terminada = True
        self.resultado = "perdida"
        self.punto_final = (x, y)
        return texto

    def agotada(self):
        return self.perder_balon(
            f"  Min {self.minuto}: se acaba el tiempo de la jugada: la defensa se reorganiza y recupera el balón.",
            self.portador.x, self.portador.y)

    # ---------- Las tres acciones del manager ----------

    def pasar(self, objetivo):
        # Devuelve el texto de lo ocurrido. Si self.terminada es True, se ha perdido el balón.
        if self.terminada:
            return None
        if self.acciones >= MAX_ACCIONES:
            return self.agotada()
        origen = self.portador
        if random.random() < self.prob_pase(objetivo):
            self.asistente = origen.jugador
            self.portador = objetivo
            self.acciones += 1
            self.mover_el_resto()
            return f"  Min {self.minuto}: {origen.apellido} pasa a {objetivo.apellido}."
        rival, _ = self.rival_mas_cercano_al_segmento(origen.x, origen.y, objetivo.x, objetivo.y)
        return self.perder_balon(f"  Min {self.minuto}: {rival.apellido} intercepta el pase de {origen.apellido}.",
                                 rival.x, rival.y)

    def conducir(self, x, y):
        # Avanza con el balón hacia (x, y), con un máximo de PASO_MAX metros por acción
        if self.terminada:
            return None
        h = self.portador
        dx, dy = x - h.x, y - h.y
        distancia = math.hypot(dx, dy)
        if distancia < 2.0:
            return None   # clic demasiado cerca: no cuenta como acción
        if self.acciones >= MAX_ACCIONES:
            return self.agotada()
        if distancia > PASO_MAX:
            dx, dy = dx * PASO_MAX / distancia, dy * PASO_MAX / distancia
        destino = (limitar(h.x + dx, 5, 102), limitar(h.y + dy, 1, CAMPO_Y - 1))

        rival, d = self.rival_mas_cercano_al_segmento(h.x, h.y, destino[0], destino[1])
        if rival is not None and d < RADIO_DUELO:
            if random.random() >= probabilidad_exito(nivel_de(h.jugador), nivel_de(rival.jugador)):
                return self.perder_balon(f"  Min {self.minuto}: {rival.apellido} le quita el balón a {h.apellido}.",
                                         rival.x, rival.y)
            texto = f"  Min {self.minuto}: {h.apellido} supera a {rival.apellido} en el regate."
        else:
            texto = f"  Min {self.minuto}: {h.apellido} avanza con el balón."
        h.x, h.y = destino
        self.asistente = None
        self.acciones += 1
        self.mover_el_resto()
        return texto

    def chutar(self, dx, dy, potencia):
        # (dx, dy) es la dirección del chute. Deja el resultado en self.resultado / self.texto_final
        h = self.portador
        tirador = h.jugador
        self.tirador = tirador
        self.terminada = True
        nivel = nivel_de(tirador)
        inicio = f"  Min {self.minuto}: {h.apellido} ({self.ocasion.plantel_ataque.equipo.nombre})"

        if dx <= 0.5:
            self.resultado = "fuera"
            self.texto_final = f"{inicio} chuta en dirección contraria a la portería y la manda lejos."
            self.punto_final = (limitar(h.x - 10, 0, CAMPO_X), h.y)
            return

        # Dónde cruzaría la línea de gol el chute si fuera perfecto, y cuánto se desvía
        y_apuntada = h.y + dy * (CAMPO_X - h.x) / dx
        distancia = math.hypot(CAMPO_X - h.x, CENTRO_Y - h.y)
        error = ((0.8 + distancia * 0.06) * (0.8 + 0.6 * (potencia - 0.25) / 0.75)
                 * 75 / max(40, nivel))
        y_real = y_apuntada + random.gauss(0, error)
        final_y = limitar(y_real, 0, CAMPO_Y)

        # ¿Se cruza un defensa en el camino?
        for rival in sorted(self.rivales, key=lambda r: r.x):
            d, t = distancia_a_segmento(rival.x, rival.y, h.x, h.y, CAMPO_X, y_real)
            if 0.05 < t < 0.95 and d < 1.8 and random.random() < 0.55:
                self.resultado = "bloqueo"
                self.texto_final = f"{inicio} dispara, pero {rival.apellido} bloquea el chute."
                self.punto_final = (rival.x, rival.y)
                return

        desvio = abs(y_real - CENTRO_Y)
        if desvio > MEDIA_PORTERIA:
            self.resultado = "fuera"
            self.punto_final = (CAMPO_X + 1, final_y)
            if desvio < MEDIA_PORTERIA + 0.6:
                self.texto_final = f"{inicio} dispara y el balón se estrella en el palo."
            else:
                self.texto_final = f"{inicio} dispara y el balón se va fuera."
            return

        # El chute va entre los palos: ahora le toca al portero
        self.punto_final = (CAMPO_X - 0.5, y_real)
        if self.portero is not None:
            esquina = desvio / MEDIA_PORTERIA                    # 0 = al centro, 1 = pegado al palo
            # Probabilidad de marcar un tiro a puerta: cae deprisa con la distancia
            p_gol = (CALIDAD_CHUTE * math.exp(-distancia / CAIDA_DISTANCIA)
                     * (nivel / nivel_de(self.portero.jugador)) ** 2    # tirador contra portero
                     * (0.65 + 0.7 * esquina)                           # ajustar al palo ayuda
                     * (0.8 + 0.4 * (potencia - 0.25) / 0.75))          # chutar fuerte ayuda
            p_parada = 1 - limitar(p_gol, 0.02, 0.85)
            if random.random() < p_parada:
                self.resultado = "parada"
                self.texto_final = f"{inicio} dispara y {self.portero.apellido} se estira y la detiene."
                return
        self.resultado = "gol"
        self.texto_final = ""   # el gol lo cuenta el Partido, que sabe el marcador