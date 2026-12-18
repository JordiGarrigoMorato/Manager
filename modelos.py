import random

from constantes import (MIN_PLANTILLA, MAX_PLANTILLA, FORMACIONES,
                        RECUPERACION_DIARIA, NOMBRES, APELLIDOS)
from plantillas_reales import ANIO_DATOS


def formatear_dinero(cantidad):
    # 78.650.000 -> "78,65M"   780.000 -> "780.000 €"
    if cantidad >= 1_000_000:
        millones = f"{cantidad / 1_000_000:.2f}".rstrip("0").rstrip(".")
        return millones.replace(".", ",") + "M"
    return f"{cantidad:,}".replace(",", ".") + " €"


FACTOR_VENTA = 0.5   # si tú pones a un jugador a la venta, te pagan este porcentaje de su valor


class Oferta:
    # Una oferta que un club rival hace por uno de tus jugadores
    def __init__(self, jugador, comprador, importe, maximo, caduca):
        self.jugador = jugador
        self.comprador = comprador   # el Equipo que ofrece
        self.importe = importe       # lo que ofrece ahora
        self.maximo = maximo         # hasta cuánto llegaría de verdad (no lo ves)
        self.caduca = caduca         # número de día en el que la oferta se retira
        self.contraofertada = False  # solo se puede negociar una vez


def valor_de_mercado(nivel, edad):
    # Cuánto vale un jugador: crece muy deprisa con el nivel y los jóvenes valen más
    valor = 200_000_000 * (nivel / 100) ** 6
    if edad <= 21:
        valor *= 1.5
    elif edad <= 24:
        valor *= 1.25
    elif edad >= 33:
        valor *= 0.5
    elif edad >= 30:
        valor *= 0.75
    return int(round(valor, -4))   # redondeado a decenas de miles


class Jugador:
    def __init__(self, nombre, posicion, edad, nivel, valor):
        self.nombre = nombre
        self.posicion = posicion  # POR, DEF, MED, DEL
        self.edad = edad
        self.nivel = nivel        # de 1 a 100
        self.valor = valor        # en euros
        self.amarillas = 0        # amarillas acumuladas en la temporada
        self.sancion = 0          # partidos de suspensión pendientes
        self.energia = 100        # de 0 a 100
        self.club = ""            # club de origen (vacío = libre)

    def nivel_efectivo(self):
        # Con la energía al 100 % rinde su nivel completo; con 0 % rinde un 70 % de su nivel
        return self.nivel * (0.7 + 0.3 * self.energia / 100)

    def __str__(self):
        texto = f"{self.nombre} ({self.posicion}) - Edad: {self.edad} - Nivel: {self.nivel} - Energía: {self.energia:.0f}% - Valor: {self.valor:,}€"
        if self.amarillas > 0:
            texto += f" - Amarillas: {self.amarillas}"
        if self.sancion > 0:
            texto += " - SANCIONADO"
        return texto

    def envejecer(self):
        self.edad += 1
        if self.edad <= 24:
            cambio = random.randint(0, 5)    # los jóvenes mejoran
        elif self.edad <= 29:
            cambio = random.randint(-2, 2)   # en su mejor momento
        else:
            cambio = random.randint(-5, 0)   # los veteranos bajan
        self.nivel = max(40, min(95, self.nivel + cambio))
        self.valor = valor_de_mercado(self.nivel, self.edad)


class Equipo:
    def __init__(self, nombre, presupuesto):
        self.nombre = nombre
        self.presupuesto = presupuesto
        self.plantilla = []
        self.partidos = 0
        self.puntos = 0
        self.goles_favor = 0
        self.goles_contra = 0
        self.formacion = "4-4-2"
        self.tactica = "equilibrada"
        self.once_manual = []   # once elegido a mano (vacío = automático)

    def fichar(self, jugador):
        self.plantilla.append(jugador)

    def mostrar_plantilla(self):
        print(f"\n--- {self.nombre} (Presupuesto: {self.presupuesto:,}€) ---")
        for jugador in self.plantilla:
            print(jugador)

    def registrar_resultado(self, goles_favor, goles_contra):
        self.partidos += 1
        self.goles_favor += goles_favor
        self.goles_contra += goles_contra
        if goles_favor > goles_contra:
            self.puntos += 3
        elif goles_favor == goles_contra:
            self.puntos += 1

    def comprar_jugador(self, jugador, mercado):
        if jugador.valor > self.presupuesto:
            print("No tienes presupuesto suficiente.")
        elif len(self.plantilla) >= MAX_PLANTILLA:
            print("Tu plantilla está llena.")
        else:
            self.presupuesto -= jugador.valor
            self.plantilla.append(jugador)
            mercado.remove(jugador)
            print(f"Has fichado a {jugador.nombre} por {jugador.valor:,}€")

    def precio_venta(self, jugador):
        return int(jugador.valor * FACTOR_VENTA)

    def vender_jugador(self, jugador, mercado):
        if len(self.plantilla) <= MIN_PLANTILLA:
            print(f"No puedes vender: necesitas al menos {MIN_PLANTILLA} jugadores.")
        else:
            self.plantilla.remove(jugador)
            self.presupuesto += self.precio_venta(jugador)
            jugador.club = self.nombre
            mercado.append(jugador)
            print(f"Has vendido a {jugador.nombre} por {self.precio_venta(jugador):,}€")

    def nueva_temporada(self):
        # Reiniciamos las estadísticas de la liga
        self.partidos = 0
        self.puntos = 0
        self.goles_favor = 0
        self.goles_contra = 0
        # Ingresos de la nueva temporada
        self.presupuesto += random.randint(20_000_000, 60_000_000)
        # Todos los jugadores cumplen un año; los más veteranos se retiran
        retirados = []
        for jugador in list(self.plantilla):
            jugador.amarillas = 0
            jugador.energia = 100
            jugador.envejecer()
            if jugador.edad >= 37:
                retirados.append(jugador.nombre)
                self.plantilla.remove(jugador)
                self.plantilla.append(generar_jugador(jugador.posicion, 18, 21))
        return retirados

    def alineacion_titular(self):
        titulares = []
        for posicion, cantidad in FORMACIONES[self.formacion].items():
            # Primero, los que tú has elegido (si siguen en el club y no están sancionados)
            elegidos = [j for j in self.once_manual
                        if j in self.plantilla and j.posicion == posicion and j.sancion == 0][:cantidad]
            # Los huecos que queden se completan con los mejores disponibles de esa posición
            candidatos = [j for j in self.plantilla
                          if j.posicion == posicion and j.sancion == 0 and j not in elegidos]
            candidatos.sort(key=lambda j: j.nivel_efectivo(), reverse=True)
            titulares += elegidos + candidatos[:cantidad - len(elegidos)]
        # Si falta gente en alguna posición, completamos con los mejores que queden
        if len(titulares) < 11:
            resto = [j for j in self.plantilla if j not in titulares and j.sancion == 0]
            resto.sort(key=lambda j: j.nivel_efectivo(), reverse=True)
            titulares += resto[:11 - len(titulares)]
        return titulares

    def recuperar_energia(self):
        # Se llama una vez por cada día de descanso
        for jugador in self.plantilla:
            jugador.energia = min(100, jugador.energia + RECUPERACION_DIARIA)


def generar_jugador(posicion, edad_min=18, edad_max=35):
    nombre = f"{random.choice(NOMBRES)} {random.choice(APELLIDOS)}"
    edad = random.randint(edad_min, edad_max)
    nivel = random.randint(50, 80)
    valor = valor_de_mercado(nivel, edad)
    return Jugador(nombre, posicion, edad, nivel, valor)


def generar_equipo(nombre):
    equipo = Equipo(nombre, random.randint(30_000_000, 100_000_000))
    estructura = ["POR"] * 2 + ["DEF"] * 6 + ["MED"] * 6 + ["DEL"] * 4
    for posicion in estructura:
        equipo.fichar(generar_jugador(posicion))
    return equipo


def generar_equipo_real(nombre, datos):
    # Crea un equipo con jugadores reales a partir de plantillas_reales.py
    equipo = Equipo(nombre, datos["presupuesto"])
    equipo.formacion = datos.get("formacion", "4-4-2")
    equipo.tactica = datos.get("tactica", "equilibrada")
    for nombre_jugador, posicion, nacimiento, nivel in datos["jugadores"]:
        edad = ANIO_DATOS - nacimiento
        equipo.fichar(Jugador(nombre_jugador, posicion, edad, nivel, valor_de_mercado(nivel, edad)))
    return equipo


def generar_mercado(cantidad=12):
    posiciones = ["POR", "DEF", "MED", "DEL"]
    return [generar_jugador(random.choice(posiciones)) for _ in range(cantidad)]


def calcular_fuerza(equipo):
    titulares = equipo.alineacion_titular()
    return sum(j.nivel_efectivo() for j in titulares) / 11


def fuerza_por_lineas(equipo):
    # Nivel medio efectivo de cada línea del once: {"DEF": ..., "MED": ..., "DEL": ...}
    titulares = equipo.alineacion_titular()
    resultado = {}
    for posicion in ["DEF", "MED", "DEL"]:
        jugadores = [j for j in titulares if j.posicion == posicion]
        if jugadores:
            resultado[posicion] = sum(j.nivel_efectivo() for j in jugadores) / len(jugadores)
        else:
            resultado[posicion] = 0   # por ejemplo, en un 4-6-0 no hay delanteros
    return resultado