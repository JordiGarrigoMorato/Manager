from modelos import calcular_fuerza


def ordenar_clasificacion(liga):
    # Devuelve los equipos ordenados por puntos, diferencia de goles y goles a favor
    return sorted(
        liga,
        key=lambda e: (e.puntos, e.goles_favor - e.goles_contra, e.goles_favor),
        reverse=True,
    )


def mostrar_clasificacion(liga):
    tabla = ordenar_clasificacion(liga)
    print(f"\n{'Pos':<5}{'Equipo':<18}{'PJ':>3}{'PTS':>5}{'GF':>5}{'GC':>5}{'DG':>5}")
    for posicion, e in enumerate(tabla, start=1):
        dg = e.goles_favor - e.goles_contra
        print(f"{posicion:<5}{e.nombre:<18}{e.partidos:>3}{e.puntos:>5}{e.goles_favor:>5}{e.goles_contra:>5}{dg:>5}")


def mostrar_fuerzas(liga):
    print("\n--- Fuerza de los equipos ---")
    ranking = sorted(liga, key=calcular_fuerza, reverse=True)
    for posicion, equipo in enumerate(ranking, start=1):
        print(f"{posicion}. {equipo.nombre:<18}{calcular_fuerza(equipo):.1f}")


def menu_cambio_club(liga, mi_equipo):
    otros = [e for e in liga if e is not mi_equipo]
    print("\n===== OFERTAS DE OTROS CLUBES =====")
    print(f"Ahora entrenas al {mi_equipo.nombre}.")
    for i, equipo in enumerate(otros, start=1):
        print(f"{i}. {equipo.nombre} (fuerza {calcular_fuerza(equipo):.1f}, presupuesto {equipo.presupuesto:,}€)")
    eleccion = input("Número del club al que quieres ir (Enter para quedarte): ")
    if eleccion.isdigit() and 1 <= int(eleccion) <= len(otros):
        nuevo = otros[int(eleccion) - 1]
        mi_equipo.once_manual = []   # el club que dejas vuelve a elegir su once automáticamente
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