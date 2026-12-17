import os
import pickle
from datetime import date

from modelos import generar_equipo_real, generar_mercado
from plantillas_reales import CLUBES_LALIGA, ANIO_DATOS
from calendario import (generar_calendario, generar_dias, descripcion_proximo_dia,
                        formatear_fecha)
from liga import ordenar_clasificacion
from partido import Partido, simular_rapido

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
        return pickle.load(archivo)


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
        self.dia_actual += 1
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
        self.apuntar_noticias([f"¡Ahora eres el entrenador del {nuevo.nombre}!"])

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