import random

MIN_PLANTILLA = 16
MAX_PLANTILLA = 25

FORMACIONES = {
    "4-4-2":   {"POR": 1, "DEF": 4, "MED": 4, "DEL": 2},
    "4-3-3":   {"POR": 1, "DEF": 4, "MED": 3, "DEL": 3},
    "4-2-3-1": {"POR": 1, "DEF": 4, "MED": 5, "DEL": 1},
    "4-2-4":   {"POR": 1, "DEF": 4, "MED": 2, "DEL": 4},
    "4-6-0":   {"POR": 1, "DEF": 4, "MED": 6, "DEL": 0},
    "3-5-2":   {"POR": 1, "DEF": 3, "MED": 5, "DEL": 2},
    "3-4-3":   {"POR": 1, "DEF": 3, "MED": 4, "DEL": 3},
    "3-6-1":   {"POR": 1, "DEF": 3, "MED": 6, "DEL": 1},
    "3-3-4":   {"POR": 1, "DEF": 3, "MED": 3, "DEL": 4},
    "3-2-5":   {"POR": 1, "DEF": 3, "MED": 2, "DEL": 5},
    "5-3-2":   {"POR": 1, "DEF": 5, "MED": 3, "DEL": 2},
    "5-4-1":   {"POR": 1, "DEF": 5, "MED": 4, "DEL": 1},
    "5-2-3":   {"POR": 1, "DEF": 5, "MED": 2, "DEL": 3},
    "6-3-1":   {"POR": 1, "DEF": 6, "MED": 3, "DEL": 1},
    "2-3-5":   {"POR": 1, "DEF": 2, "MED": 3, "DEL": 5},
}

TACTICAS = {
    "muy ofensiva":  {"ataque": 8,  "defensa": -8},
    "ofensiva":      {"ataque": 4,  "defensa": -4},
    "equilibrada":   {"ataque": 0,  "defensa": 0},
    "defensiva":     {"ataque": -4, "defensa": 4},
    "muy defensiva": {"ataque": -8, "defensa": 8},
}


class Jugador:
    def __init__(self, nombre, posicion, edad, nivel, valor):
        self.nombre = nombre
        self.posicion = posicion  # POR, DEF, MED, DEL
        self.edad = edad
        self.nivel = nivel        # de 1 a 100
        self.valor = valor        # en euros

    def __str__(self):
        return f"{self.nombre} ({self.posicion}) - Edad: {self.edad} - Nivel: {self.nivel} - Valor: {self.valor:,}€"

    def envejecer(self):
        self.edad += 1
        if self.edad <= 24:
            cambio = random.randint(0, 5)    # los jóvenes mejoran
        elif self.edad <= 29:
            cambio = random.randint(-2, 2)   # en su mejor momento
        else:
            cambio = random.randint(-5, 0)   # los veteranos bajan
        self.nivel = max(40, min(95, self.nivel + cambio))
        self.valor = self.nivel * random.randint(15_000, 25_000)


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

    def vender_jugador(self, jugador, mercado):
        if len(self.plantilla) <= MIN_PLANTILLA:
            print(f"No puedes vender: necesitas al menos {MIN_PLANTILLA} jugadores.")
        else:
            self.plantilla.remove(jugador)
            self.presupuesto += jugador.valor
            mercado.append(jugador)
            print(f"Has vendido a {jugador.nombre} por {jugador.valor:,}€")

    def nueva_temporada(self):
        # Reiniciamos las estadísticas de la liga
        self.partidos = 0
        self.puntos = 0
        self.goles_favor = 0
        self.goles_contra = 0
        # Ingresos de la nueva temporada
        self.presupuesto += random.randint(2_000_000, 5_000_000)
        # Todos los jugadores cumplen un año; los más veteranos se retiran
        retirados = []
        for jugador in list(self.plantilla):
            jugador.envejecer()
            if jugador.edad >= 37:
                retirados.append(jugador.nombre)
                self.plantilla.remove(jugador)
                self.plantilla.append(generar_jugador(jugador.posicion, 18, 21))
        return retirados

    def alineacion_titular(self):
        titulares = []
        for posicion, cantidad in FORMACIONES[self.formacion].items():
            candidatos = [j for j in self.plantilla if j.posicion == posicion]
            candidatos.sort(key=lambda j: j.nivel, reverse=True)
            titulares += candidatos[:cantidad]
        # Si falta gente en alguna posición, completamos con los mejores que queden
        if len(titulares) < 11:
            resto = [j for j in self.plantilla if j not in titulares]
            resto.sort(key=lambda j: j.nivel, reverse=True)
            titulares += resto[:11 - len(titulares)]
        return titulares


NOMBRES = ["Carlos", "Luis", "Pablo", "Javier", "Miguel", "David",
           "Sergio", "Álvaro", "Diego", "Marcos", "Iván", "Raúl"]
APELLIDOS = ["Ruiz", "Gómez", "Torres", "Martín", "López", "Sánchez",
             "Pérez", "Romero", "Navarro", "Díaz", "Vega", "Ortiz"]


def generar_jugador(posicion, edad_min=18, edad_max=35):
    nombre = f"{random.choice(NOMBRES)} {random.choice(APELLIDOS)}"
    edad = random.randint(edad_min, edad_max)
    nivel = random.randint(50, 80)
    valor = nivel * random.randint(15_000, 25_000)
    return Jugador(nombre, posicion, edad, nivel, valor)


def generar_equipo(nombre):
    equipo = Equipo(nombre, random.randint(2_000_000, 10_000_000))
    estructura = ["POR"] * 2 + ["DEF"] * 6 + ["MED"] * 6 + ["DEL"] * 4
    for posicion in estructura:
        equipo.fichar(generar_jugador(posicion))
    return equipo


def calcular_fuerza(equipo):
    titulares = equipo.alineacion_titular()
    return sum(j.nivel for j in titulares) / 11


def generar_goles(ataque, defensa):
    probabilidad = min(0.6, 0.15 * (ataque / defensa) ** 3)
    goles = 0
    for _ in range(10):  # cada equipo tiene 10 ocasiones
        if random.random() < probabilidad:
            goles += 1
    return goles


def simular_partido(local, visitante):
    fuerza_local = calcular_fuerza(local) + 3  # ventaja de jugar en casa
    fuerza_visitante = calcular_fuerza(visitante)

    ataque_local = fuerza_local + TACTICAS[local.tactica]["ataque"]
    defensa_local = fuerza_local + TACTICAS[local.tactica]["defensa"]
    ataque_visitante = fuerza_visitante + TACTICAS[visitante.tactica]["ataque"]
    defensa_visitante = fuerza_visitante + TACTICAS[visitante.tactica]["defensa"]

    goles_local = generar_goles(ataque_local, defensa_visitante)
    goles_visitante = generar_goles(ataque_visitante, defensa_local)

    print(f"{local.nombre} {goles_local} - {goles_visitante} {visitante.nombre}")
    return goles_local, goles_visitante


def generar_calendario(equipos):
    equipos = list(equipos)
    n = len(equipos)
    ida = []
    for _ in range(n - 1):
        jornada = []
        for i in range(n // 2):
            jornada.append((equipos[i], equipos[n - 1 - i]))
        ida.append(jornada)
        equipos.insert(1, equipos.pop())  # rotamos los equipos
    vuelta = [[(visitante, local) for (local, visitante) in jornada] for jornada in ida]
    return ida + vuelta


def jugar_jornada(jornada):
    for local, visitante in jornada:
        goles_local, goles_visitante = simular_partido(local, visitante)
        local.registrar_resultado(goles_local, goles_visitante)
        visitante.registrar_resultado(goles_visitante, goles_local)


def mostrar_clasificacion(liga):
    tabla = sorted(
        liga,
        key=lambda e: (e.puntos, e.goles_favor - e.goles_contra, e.goles_favor),
        reverse=True,
    )
    print(f"\n{'Pos':<5}{'Equipo':<18}{'PJ':>3}{'PTS':>5}{'GF':>5}{'GC':>5}{'DG':>5}")
    for posicion, e in enumerate(tabla, start=1):
        dg = e.goles_favor - e.goles_contra
        print(f"{posicion:<5}{e.nombre:<18}{e.partidos:>3}{e.puntos:>5}{e.goles_favor:>5}{e.goles_contra:>5}{dg:>5}")


def mostrar_menu(temporada, jornada_actual, total_jornadas):
    print(f"\n===== MENÚ - Temporada {temporada} (jornada {jornada_actual}/{total_jornadas}) =====")
    print("1. Ver mi plantilla")
    print("2. Jugar siguiente jornada")
    print("3. Ver clasificación")
    print("4. Ver fuerza de los equipos")
    print("5. Mercado de fichajes")
    print("6. Fin de temporada (cambiar de club y empezar la siguiente)")
    print("7. Alineación, formación y táctica")
    print("8. Salir")
    return input("Elige una opción: ")


def menu_cambio_club(liga, mi_equipo):
    otros = [e for e in liga if e is not mi_equipo]
    print("\n===== OFERTAS DE OTROS CLUBES =====")
    print(f"Ahora entrenas al {mi_equipo.nombre}.")
    for i, equipo in enumerate(otros, start=1):
        print(f"{i}. {equipo.nombre} (fuerza {calcular_fuerza(equipo):.1f}, presupuesto {equipo.presupuesto:,}€)")
    eleccion = input("Número del club al que quieres ir (Enter para quedarte): ")
    if eleccion.isdigit() and 1 <= int(eleccion) <= len(otros):
        nuevo = otros[int(eleccion) - 1]
        print(f"¡Ahora eres el entrenador del {nuevo.nombre}!")
        return nuevo
    print(f"Sigues en el {mi_equipo.nombre}.")
    return mi_equipo


def preparar_nueva_temporada(liga, mi_equipo):
    for equipo in liga:
        retirados = equipo.nueva_temporada()
        if equipo is mi_equipo:
            for nombre in retirados:
                print(f"{nombre} se retira del fútbol. Entra un joven de la cantera.")


def mostrar_fuerzas(liga):
    print("\n--- Fuerza de los equipos ---")
    ranking = sorted(liga, key=calcular_fuerza, reverse=True)
    for posicion, equipo in enumerate(ranking, start=1):
        print(f"{posicion}. {equipo.nombre:<18}{calcular_fuerza(equipo):.1f}")


def mostrar_alineacion(equipo):
    titulares = equipo.alineacion_titular()
    print(f"\n--- Alineación del {equipo.nombre} ({equipo.formacion}, táctica {equipo.tactica}) ---")
    for posicion in ["POR", "DEF", "MED", "DEL"]:
        for jugador in titulares:
            if jugador.posicion == posicion:
                print(jugador)
    print(f"Fuerza del once: {calcular_fuerza(equipo):.1f}")


def menu_alineacion(equipo):
    mostrar_alineacion(equipo)
    nombres = list(FORMACIONES.keys())
    print("\nFormaciones disponibles:")
    for i, nombre in enumerate(nombres, start=1):
        print(f"{i}. {nombre}")
    eleccion = input("Número de formación (Enter para dejarla como está): ")
    if eleccion.isdigit() and 1 <= int(eleccion) <= len(nombres):
        equipo.formacion = nombres[int(eleccion) - 1]
        print(f"Formación cambiada a {equipo.formacion}")
        mostrar_alineacion(equipo)

    tacticas = list(TACTICAS.keys())
    print(f"\nTáctica actual: {equipo.tactica}")
    for i, nombre in enumerate(tacticas, start=1):
        print(f"{i}. {nombre}")
    eleccion = input("Número de táctica (Enter para dejarla como está): ")
    if eleccion.isdigit() and 1 <= int(eleccion) <= len(tacticas):
        equipo.tactica = tacticas[int(eleccion) - 1]
        print(f"Táctica cambiada a {equipo.tactica}")


def generar_mercado(cantidad=12):
    posiciones = ["POR", "DEF", "MED", "DEL"]
    return [generar_jugador(random.choice(posiciones)) for _ in range(cantidad)]


def elegir_jugador(lista, titulo):
    print(f"\n--- {titulo} ---")
    for i, jugador in enumerate(lista, start=1):
        print(f"{i}. {jugador}")
    eleccion = input("Número del jugador (Enter para cancelar): ")
    if eleccion.isdigit() and 1 <= int(eleccion) <= len(lista):
        return lista[int(eleccion) - 1]
    return None


def menu_mercado(equipo, mercado):
    while True:
        print(f"\n===== MERCADO (Presupuesto: {equipo.presupuesto:,}€) =====")
        print("1. Comprar jugador")
        print("2. Vender jugador")
        print("3. Volver")
        opcion = input("Elige una opción: ")

        if opcion == "1":
            jugador = elegir_jugador(mercado, "Jugadores disponibles")
            if jugador is not None:
                equipo.comprar_jugador(jugador, mercado)
        elif opcion == "2":
            jugador = elegir_jugador(equipo.plantilla, "Tu plantilla")
            if jugador is not None:
                equipo.vender_jugador(jugador, mercado)
        elif opcion == "3":
            break
        else:
            print("Opción no válida.")


# ---------- PROGRAMA PRINCIPAL ----------

nombres_equipos = ["Mi FC", "Real Norte", "Atlético Sur", "Deportivo Este"]
liga = [generar_equipo(nombre) for nombre in nombres_equipos]

mi_equipo = liga[0]
calendario = generar_calendario(liga)
jornada_actual = 0
temporada = 1
mercado = generar_mercado()

while True:
    opcion = mostrar_menu(temporada, jornada_actual, len(calendario))

    if opcion == "1":
        mi_equipo.mostrar_plantilla()

    elif opcion == "2":
        if jornada_actual < len(calendario):
            print(f"\n=== Jornada {jornada_actual + 1} ===")
            jugar_jornada(calendario[jornada_actual])
            jornada_actual += 1
            if jornada_actual == len(calendario):
                print("\n¡La temporada ha terminado!")
                mostrar_clasificacion(liga)
        else:
            print("La temporada ya ha terminado. Usa la opción 6 para pasar a la siguiente.")

    elif opcion == "3":
        mostrar_clasificacion(liga)

    elif opcion == "4":
        mostrar_fuerzas(liga)

    elif opcion == "5":
        menu_mercado(mi_equipo, mercado)

    elif opcion == "6":
        if jornada_actual < len(calendario):
            print("La temporada aún no ha terminado.")
        else:
            mi_equipo = menu_cambio_club(liga, mi_equipo)
            preparar_nueva_temporada(liga, mi_equipo)
            temporada += 1
            calendario = generar_calendario(liga)
            jornada_actual = 0
            mercado = generar_mercado()
            print(f"\n=== Comienza la temporada {temporada} ===")

    elif opcion == "7":
        menu_alineacion(mi_equipo)

    elif opcion == "8":
        print("¡Hasta pronto, míster!")
        break

    else:
        print("Opción no válida.")