import os
import pickle
import random
from datetime import date

from modelos import generar_equipo_real, generar_mercado, Oferta, formatear_dinero as dinero
from constantes import MIN_PLANTILLA, MAX_PLANTILLA
from plantillas_reales import CLUBES_LALIGA, ANIO_DATOS
from calendario import (generar_calendario, generar_dias, descripcion_proximo_dia,
                        formatear_fecha)
from liga import ordenar_clasificacion
from partido import Partido, simular_rapido

PROBABILIDAD_FICHAJE_RIVAL = 0.05   # por club y jornada; súbela para un mercado más movido
# Periodos de fichajes: (nombre, jornada en la que abre, jornada en la que cierra)
# Abre cuando ya se han jugado "abre" jornadas y cierra cuando se han jugado "cierra".
VENTANAS_MERCADO = (("verano", 0, 5), ("invierno", 19, 23))
PROBABILIDAD_OFERTA_ABIERTO = 0.02   # por club y día con el mercado abierto
PROBABILIDAD_OFERTA_CERRADO = 0.0004  # por club y día con el mercado cerrado (casi nunca)
MAX_OFERTAS = 3                     # ofertas pendientes a la vez
DIAS_OFERTA = 8                     # días que tienes para responder
DIAS_AVISO_OFERTA = 2               # con estos días o menos, salta el punto rojo
DIAS_MINIMOS_OFERTA = 4             # no llegan ofertas nuevas si el mercado cierra en menos días
LIMITE_POR_POSICION = {"POR": 3, "DEF": 9, "MED": 9, "DEL": 7}

# La partida se guarda en la misma carpeta que este archivo
ARCHIVO_PARTIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "partida.sav")


def hay_partida_guardada():
    return os.path.exists(ARCHIVO_PARTIDA)


def guardar_partida(juego):
    # Primero se escribe en un archivo temporal: si algo falla a medias, la partida anterior sigue intacta
    temporal = ARCHIVO_PARTIDA + ".tmp"
    with open(temporal, "wb") as archivo:
        pickle.dump(juego, archivo)
    os.replace(temporal, ARCHIVO_PARTIDA)


def cargar_partida():
    # Ojo: no cargues nunca un partida.sav que te haya pasado otra persona (pickle puede ejecutar código)
    with open(ARCHIVO_PARTIDA, "rb") as archivo:
        juego = pickle.load(archivo)
    if not hasattr(juego, "ofertas_recibidas"):   # partidas guardadas antes de las ofertas
        juego.ofertas_recibidas = []
    if not hasattr(juego, "objetivo"):   # partidas guardadas antes de que existieran los objetivos
        juego.objetivo = juego.calcular_objetivo()
    return juego


def fuerza_base(equipo):
    # Nivel medio de los 11 mejores: no depende del cansancio ni de las sanciones
    mejores = sorted((j.nivel for j in equipo.plantilla), reverse=True)[:11]
    return sum(mejores) / len(mejores)


def jugar_jornada_rapida(jornada, partido_jugado=None):
    # Juega todos los partidos de la jornada de golpe y sin imprimir nada.
    # Si ya se ha jugado mi partido en directo (partido_jugado), se usa su resultado.
    resultados = {}
    for local, visitante in jornada:
        if (partido_jugado is not None and partido_jugado.local is local
                and partido_jugado.visitante is visitante):
            goles_local, goles_visitante = partido_jugado.goles_local, partido_jugado.goles_visitante
        else:
            goles_local, goles_visitante = simular_rapido(local, visitante)
        local.registrar_resultado(goles_local, goles_visitante)
        visitante.registrar_resultado(goles_visitante, goles_local)
        resultados[(local, visitante)] = (goles_local, goles_visitante)
    return resultados


class Juego:
    # Todo lo que la partida "recuerda": equipos, calendario, día actual, noticias...
    def __init__(self):
        self.liga = [generar_equipo_real(nombre, datos) for nombre, datos in CLUBES_LALIGA.items()]
        self.mi_equipo = self.liga[0]
        self.temporada = 1
        self.mercado = generar_mercado()
        self.noticias = []   # los sucesos más recientes, el último primero
        self.preparar_temporada()

    def preparar_temporada(self):
        self.calendario = generar_calendario(self.liga)
        self.dias = generar_dias(self.calendario, date(2025 + self.temporada, 8, 15))
        self.dia_actual = 0
        self.jornada_actual = 0
        self.resultados = {}   # número de jornada -> resultados de esa jornada
        self.objetivo = self.calcular_objetivo()
        self.ofertas_recibidas = []

    # ---------- La directiva ----------

    def ranking_por_fuerza(self):
        return sorted(self.liga, key=fuerza_base, reverse=True)

    def calcular_objetivo(self):
        # puesto = lo que vale tu plantilla comparada con las demás (1 = la mejor)
        puesto = self.ranking_por_fuerza().index(self.mi_equipo) + 1
        if puesto <= 4:
            return puesto                # a los grandes no se les perdona nada
        if puesto <= 6:
            return puesto + 1            # un puesto de margen
        return min(17, puesto + 2)       # al resto, dos puestos de margen

    def texto_objetivo(self):
        if self.objetivo == 1:
            return "ganar la liga"
        return f"quedar {self.objetivo}º o mejor"

    def balance_temporada(self):
        # Devuelve (puesto final, objetivo cumplido, despedido)
        puesto = self.clasificacion().index(self.mi_equipo) + 1
        cumplido = puesto <= self.objetivo
        margen = 2 if self.objetivo <= 4 else 4   # los grandes tienen menos paciencia
        despedido = puesto > min(self.objetivo + margen, 19)
        return puesto, cumplido, despedido

    def premio(self):
        puesto, cumplido, _ = self.balance_temporada()
        if not cumplido:
            return 0
        return 10_000_000 + 2_000_000 * (self.objetivo - puesto)

    def ofertas(self):
        # Clubes que te quieren para la temporada que viene (sin contar el tuyo)
        puesto, cumplido, despedido = self.balance_temporada()
        ranking = self.ranking_por_fuerza()
        mio = ranking.index(self.mi_equipo)
        mejores, peores = ranking[:mio], ranking[mio + 1:]
        if despedido:
            # Solo te llaman clubes más modestos (o los más flojos, si ya estabas en el último)
            return peores[:3] or mejores[-3:]
        if cumplido:
            # Cuanto más superes el objetivo, más arriba llegan las ofertas
            alcance = 3 + (self.objetivo - puesto)
            return mejores[-alcance:] + peores[:2]
        return peores[:3]

    def temporada_terminada(self):
        return self.dia_actual >= len(self.dias)

    def texto_proximo_dia(self):
        return descripcion_proximo_dia(self.dias, self.dia_actual, self.calendario, self.mi_equipo)

    def rival_de(self, idx):
        # Devuelve (rival, juegas_en_casa) en la jornada idx
        for local, visitante in self.calendario[idx]:
            if local is self.mi_equipo:
                return visitante, True
            if visitante is self.mi_equipo:
                return local, False
        return None, None

    def proximo_partido(self):
        # Devuelve (fecha, número de jornada, rival, juegas_en_casa) o None si no quedan partidos
        for n in range(self.dia_actual, len(self.dias)):
            fecha, idx = self.dias[n]
            if idx is not None:
                rival, en_casa = self.rival_de(idx)
                return fecha, idx + 1, rival, en_casa
        return None

    def proximos_dias(self, cantidad=5):
        lineas = []
        for fecha, idx in self.dias[self.dia_actual:self.dia_actual + cantidad]:
            if idx is None:
                texto = "Descanso"
            else:
                rival, en_casa = self.rival_de(idx)
                texto = f"Jornada {idx + 1}: {'vs' if en_casa else '@'} {rival.nombre}"
            lineas.append(f"{formatear_fecha(fecha)} · {texto}")
        return lineas

    def clasificacion(self):
        return ordenar_clasificacion(self.liga)

    def partido_en_directo(self):
        # Si hoy juega mi equipo, devuelve su Partido listo para jugarse minuto a minuto; si no, None
        if self.temporada_terminada():
            return None
        fecha, idx = self.dias[self.dia_actual]
        if idx is None:
            return None
        for local, visitante in self.calendario[idx]:
            if self.mi_equipo is local or self.mi_equipo is visitante:
                return Partido(local, visitante, self.mi_equipo)
        return None

    def mercado_rival(self):
        # Cada día de partido, algunos rivales sueltan un jugador (si tienen la plantilla llena)
        # o fichan del mercado. Con la plantilla llena no pueden fichar: antes tienen que vender.
        sucesos = []
        for equipo in self.liga:
            if equipo is self.mi_equipo or random.random() > PROBABILIDAD_FICHAJE_RIVAL:
                continue
            if len(equipo.plantilla) >= MAX_PLANTILLA:
                sobrante = min(equipo.plantilla, key=lambda j: j.nivel)
                equipo.plantilla.remove(sobrante)
                sobrante.club = equipo.nombre
                self.mercado.append(sobrante)
                continue
            base = fuerza_base(equipo)
            candidatos = [j for j in self.mercado
                          if j.valor <= equipo.presupuesto and j.nivel >= base - 2
                          and self.hay_hueco(equipo, j.posicion)]
            if candidatos:
                elegido = max(candidatos, key=lambda j: j.nivel)
                equipo.presupuesto -= elegido.valor
                equipo.plantilla.append(elegido)
                self.mercado.remove(elegido)
                elegido.club = ""
                if elegido.nivel >= 70:
                    sucesos.append(f"💼 {equipo.nombre} ficha a {elegido.nombre} "
                                   f"({elegido.posicion}, nivel {elegido.nivel}) por {dinero(elegido.valor)}.")
        return sucesos

    def hay_hueco(self, equipo, posicion):
        # ¿Le sirve a ese club otro jugador de esa posición?
        en_posicion = sum(1 for j in equipo.plantilla if j.posicion == posicion)
        return len(equipo.plantilla) < MAX_PLANTILLA and en_posicion < LIMITE_POR_POSICION[posicion]

    # ---------- Ofertas por tus jugadores ----------

    def ventana_abierta(self):
        # Devuelve (nombre, jornada de cierre) si el mercado está abierto, o None
        for nombre, abre, cierra in VENTANAS_MERCADO:
            if abre <= self.jornada_actual < cierra:
                return nombre, cierra
        return None

    def dia_de_cierre(self, cierra):
        # Número del primer día (a partir de mañana) en que ya se han jugado "cierra" jornadas
        jugadas = sum(1 for _, jornada in self.dias[:self.dia_actual + 1] if jornada is not None)
        for dia in range(self.dia_actual + 1, len(self.dias)):
            if jugadas >= cierra:
                return dia
            if self.dias[dia][1] is not None:
                jugadas += 1
        return len(self.dias)

    def texto_ventana_mercado(self):
        abierta = self.ventana_abierta()
        if abierta:
            return f"Mercado de {abierta[0]} ABIERTO (hasta la jornada {abierta[1]})"
        for nombre, abre, _ in VENTANAS_MERCADO:
            if abre > self.jornada_actual:
                return f"Mercado cerrado · el de {nombre} abre en la jornada {abre + 1}"
        return "Mercado cerrado hasta la próxima temporada"

    def generar_ofertas(self):
        sucesos = []
        abierta = self.ventana_abierta()
        probabilidad = PROBABILIDAD_OFERTA_ABIERTO if abierta else PROBABILIDAD_OFERTA_CERRADO
        caduca = self.dia_actual + DIAS_OFERTA
        if abierta:   # una oferta del periodo de fichajes no puede durar más que el periodo
            caduca = min(caduca, self.dia_de_cierre(abierta[1]))
            if caduca - self.dia_actual < DIAS_MINIMOS_OFERTA:
                return sucesos   # quedan muy pocos días: no llegan ofertas que se apagarían enseguida
        for equipo in self.liga:
            if len(self.ofertas_recibidas) >= MAX_OFERTAS:
                break
            if (equipo is self.mi_equipo or random.random() > probabilidad
                    or any(o.comprador is equipo for o in self.ofertas_recibidas)):
                continue
            base = fuerza_base(equipo)
            candidatos = [j for j in self.mi_equipo.plantilla
                          if j.nivel >= base - 1 and self.hay_hueco(equipo, j.posicion)
                          and equipo.presupuesto >= j.valor * 0.85
                          and not any(o.jugador is j for o in self.ofertas_recibidas)]
            if not candidatos:
                continue
            jugador = random.choice(candidatos)
            importe = min(int(round(jugador.valor * random.uniform(0.85, 1.05), -4)), equipo.presupuesto)
            maximo = min(int(round(jugador.valor * random.uniform(1.1, 1.4), -4)), equipo.presupuesto)
            oferta = Oferta(jugador, equipo, importe, max(importe, maximo), caduca)
            self.ofertas_recibidas.append(oferta)
            sucesos.append(f"📩 {equipo.nombre} ofrece {dinero(importe)} por {jugador.nombre}.")
        return sucesos

    def oferta_valida(self, oferta, precio):
        # Devuelve None si el trato se puede cerrar, o el motivo por el que no
        if oferta not in self.ofertas_recibidas or oferta.jugador not in self.mi_equipo.plantilla:
            return "Esa oferta ya no está disponible."
        if len(self.mi_equipo.plantilla) <= MIN_PLANTILLA:
            return f"No puedes vender: necesitas al menos {MIN_PLANTILLA} jugadores."
        if not self.hay_hueco(oferta.comprador, oferta.jugador.posicion):
            return f"El {oferta.comprador.nombre} ya no tiene hueco para él."
        if oferta.comprador.presupuesto < precio:
            return f"El {oferta.comprador.nombre} ya no puede pagar eso."
        return None

    def cerrar_trato(self, oferta, precio):
        # Pasa el jugador al comprador y el dinero a tu club; devuelve el texto de lo ocurrido
        jugador, comprador, mio = oferta.jugador, oferta.comprador, self.mi_equipo
        comprador.presupuesto -= precio
        mio.presupuesto += precio
        mio.plantilla.remove(jugador)
        if jugador in mio.once_manual:
            mio.once_manual.remove(jugador)
        comprador.plantilla.append(jugador)
        jugador.club = ""
        self.ofertas_recibidas = [o for o in self.ofertas_recibidas if o.jugador is not jugador]
        texto = f"Has vendido a {jugador.nombre} al {comprador.nombre} por {dinero(precio)}."
        self.apuntar_noticias([texto])
        return texto

    def aceptar_oferta(self, oferta):
        motivo = self.oferta_valida(oferta, oferta.importe)
        if motivo:
            self.limpiar_ofertas()
            return motivo
        return self.cerrar_trato(oferta, oferta.importe)

    def rechazar_oferta(self, oferta):
        if oferta in self.ofertas_recibidas:
            self.ofertas_recibidas.remove(oferta)
        return f"Has rechazado la oferta del {oferta.comprador.nombre} por {oferta.jugador.nombre}."

    def contraofertar(self, oferta, importe):
        # El club valora tu contraoferta. Devuelve un texto con su respuesta.
        motivo = self.oferta_valida(oferta, oferta.importe)
        if motivo:
            self.limpiar_ofertas()
            return motivo
        if oferta.contraofertada:
            return "Ya has negociado esta oferta: solo puedes aceptarla o rechazarla."
        if importe <= oferta.importe:
            return "Una contraoferta tiene que ser mayor que la oferta."
        oferta.contraofertada = True
        club = oferta.comprador
        if importe <= oferta.maximo:
            return "¡Aceptada! " + self.cerrar_trato(oferta, importe)
        if importe <= oferta.maximo * 1.2:
            oferta.importe = oferta.maximo
            return (f"El {club.nombre} no llega a tanto. Su última oferta es de "
                    f"{dinero(oferta.maximo)}: puedes aceptarla o rechazarla.")
        self.ofertas_recibidas.remove(oferta)
        return f"El {club.nombre} considera excesiva tu contraoferta y retira su oferta."

    def limpiar_ofertas(self):
        # Quita las ofertas caducadas o que ya no se pueden cerrar y devuelve el aviso de cada una
        avisos, vigentes = [], []
        for o in self.ofertas_recibidas:
            if self.dia_actual >= o.caduca:
                avisos.append(f"La oferta del {o.comprador.nombre} por {o.jugador.nombre} ha caducado.")
            elif (o.jugador not in self.mi_equipo.plantilla
                  or not self.hay_hueco(o.comprador, o.jugador.posicion)
                  or o.comprador.presupuesto < o.importe):
                avisos.append(f"El {o.comprador.nombre} ha retirado su oferta por {o.jugador.nombre}.")
            else:
                vigentes.append(o)
        self.ofertas_recibidas = vigentes
        return avisos

    def fecha_limite(self, oferta):
        # Último día en que puedes responder a la oferta
        return self.dias[min(oferta.caduca - 1, len(self.dias) - 1)][0]

    def oferta_a_punto_de_acabar(self):
        # ¿Hay alguna oferta a la que le queden dos días o menos?
        return any(o.caduca - self.dia_actual <= DIAS_AVISO_OFERTA for o in self.ofertas_recibidas)

    # ---------- Venta directa por tu cuenta ----------

    def club_comprador(self, jugador):
        # El club al que le encaja el jugador (nivel parecido al de su plantilla) y puede pagarlo
        precio = self.mi_equipo.precio_venta(jugador)
        candidatos = [e for e in self.liga
                      if e is not self.mi_equipo and e.presupuesto >= precio
                      and self.hay_hueco(e, jugador.posicion)
                      and abs(jugador.nivel - fuerza_base(e)) <= 6]
        if not candidatos:
            return None
        return min(candidatos, key=lambda e: abs(jugador.nivel - fuerza_base(e)))

    def vender_directo(self, jugador, club):
        mio = self.mi_equipo
        precio = mio.precio_venta(jugador)
        club.presupuesto -= precio
        mio.presupuesto += precio
        mio.plantilla.remove(jugador)
        if jugador in mio.once_manual:
            mio.once_manual.remove(jugador)
        club.plantilla.append(jugador)
        jugador.club = ""
        self.ofertas_recibidas = [o for o in self.ofertas_recibidas if o.jugador is not jugador]
        texto = f"Has vendido a {jugador.nombre} al {club.nombre} por {dinero(precio)}."
        self.apuntar_noticias([texto])
        return texto

    def apuntar_noticias(self, sucesos):
        # Los sucesos nuevos van arriba y solo guardamos los 8 más recientes
        for texto in reversed(sucesos):
            self.noticias.insert(0, texto)
        del self.noticias[8:]

    def avanzar_dia(self, partido_jugado=None):
        # Avanza un día y devuelve la lista de lo ocurrido.
        # Los partidos de los demás equipos se juegan de golpe; el mío puede haberse jugado en directo.
        if self.temporada_terminada():
            return ["La temporada ya ha terminado."]
        fecha, idx = self.dias[self.dia_actual]
        sucesos = []
        if idx is None:
            for equipo in self.liga:
                equipo.recuperar_energia()
            sucesos.append(f"{formatear_fecha(fecha)}: día de descanso, la plantilla recupera energía.")
        else:
            resultados = jugar_jornada_rapida(self.calendario[idx], partido_jugado)
            self.resultados[idx] = resultados
            self.jornada_actual += 1
            propios, otros = [], []
            for (local, visitante), (goles_local, goles_visitante) in resultados.items():
                texto = f"{local.nombre} {goles_local}-{goles_visitante} {visitante.nombre}"
                if self.mi_equipo is local or self.mi_equipo is visitante:
                    propios.append("★ " + texto)   # mi partido va el primero
                else:
                    otros.append(texto)
            sucesos.extend(propios + otros)
            sucesos.extend(self.mercado_rival())
        sucesos.extend(self.generar_ofertas())
        self.dia_actual += 1
        sucesos.extend(self.limpiar_ofertas())
        if self.temporada_terminada():
            sucesos.append("¡La temporada ha terminado!")
        self.apuntar_noticias(sucesos)
        return sucesos

    def cambiar_club(self, nuevo):
        # Se llama al acabar la temporada, antes de nueva_temporada()
        if nuevo is self.mi_equipo:
            return
        self.mi_equipo.once_manual = []   # el club que dejas vuelve a elegir su once automáticamente
        self.mi_equipo = nuevo
        self.objetivo = self.calcular_objetivo()
        self.apuntar_noticias([f"¡Ahora eres el entrenador del {nuevo.nombre}!"])

    def terminar_temporada(self, nuevo):
        # Cobra el premio, cambia de club si toca y empieza la temporada siguiente
        self.mi_equipo.presupuesto += self.premio()
        self.cambiar_club(nuevo)
        return self.nueva_temporada()

    def nueva_temporada(self):
        sucesos = []
        for equipo in self.liga:
            retirados = equipo.nueva_temporada()
            if equipo is self.mi_equipo:
                for nombre in retirados:
                    sucesos.append(f"{nombre} se retira del fútbol. Entra un joven de la cantera.")
        self.temporada += 1
        self.mercado = generar_mercado()
        self.preparar_temporada()
        sucesos.append(f"Comienza la temporada {self.temporada}.")
        self.apuntar_noticias(sucesos)
        return sucesos