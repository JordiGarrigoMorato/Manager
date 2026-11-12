from constantes import FORMACIONES, TACTICAS
from modelos import calcular_fuerza


def elegir_jugador(lista, titulo):
    print(f"\n--- {titulo} ---")
    for i, jugador in enumerate(lista, start=1):
        print(f"{i}. {jugador}")
    eleccion = input("Número del jugador (Enter para cancelar): ")
    if eleccion.isdigit() and 1 <= int(eleccion) <= len(lista):
        return lista[int(eleccion) - 1]
    return None


def mostrar_menu(temporada, jornada_actual, total_jornadas, proximo):
    print(f"\n===== MENÚ - Temporada {temporada} (jornada {jornada_actual}/{total_jornadas}) =====")
    print(f"Próximo día -> {proximo}")
    print("1. Ver mi plantilla")
    print("2. Avanzar al siguiente día")
    print("3. Ver calendario")
    print("4. Ver clasificación")
    print("5. Ver fuerza de los equipos")
    print("6. Mercado de fichajes")
    print("7. Fin de temporada (cambiar de club y empezar la siguiente)")
    print("8. Plantilla, formación y tácticas")
    print("9. Salir")
    return input("Elige una opción: ")


def mostrar_alineacion(equipo):
    titulares = equipo.alineacion_titular()
    print(f"\n--- Alineación del {equipo.nombre} ({equipo.formacion}, táctica {equipo.tactica}) ---")
    for posicion in ["POR", "DEF", "MED", "DEL"]:
        for jugador in titulares:
            if jugador.posicion == posicion:
                print(jugador)
    print(f"Fuerza del once: {calcular_fuerza(equipo):.1f}")


def barra_energia(energia):
    llenos = round(energia / 10)
    return "█" * llenos + "░" * (10 - llenos)


def mostrar_plantilla_completa(equipo):
    orden = {"POR": 0, "DEF": 1, "MED": 2, "DEL": 3}
    titulares = equipo.alineacion_titular()
    suplentes = [j for j in equipo.plantilla if j not in titulares]

    def linea(jugador):
        texto = (f"  {jugador.nombre:<16} {jugador.posicion}  Nivel {jugador.nivel:>2} "
                 f"(rinde {jugador.nivel_efectivo():>4.1f})  "
                 f"Energía [{barra_energia(jugador.energia)}] {jugador.energia:>3.0f}%")
        if jugador.sancion > 0:
            texto += "  SANCIONADO"
        elif jugador.energia < 50:
            texto += "  ¡cansado!"
        return texto

    print(f"\n===== PLANTILLA DEL {equipo.nombre.upper()} ({equipo.formacion}, táctica {equipo.tactica}) =====")
    print("\n--- TITULARES ---")
    for jugador in sorted(titulares, key=lambda j: orden[j.posicion]):
        print(linea(jugador))
    print("\n--- SUPLENTES ---")
    if not suplentes:
        print("  (no hay suplentes)")
    for jugador in sorted(suplentes, key=lambda j: orden[j.posicion]):
        print(linea(jugador))
    print(f"\nFuerza del once: {calcular_fuerza(equipo):.1f}")


def cambiar_titular(equipo):
    titulares = equipo.alineacion_titular()
    suplentes = [j for j in equipo.plantilla if j not in titulares and j.sancion == 0]
    if not suplentes:
        print("No tienes suplentes disponibles.")
        return
    saliente = elegir_jugador(titulares, "¿Qué titular sale del once?")
    if saliente is None:
        return
    candidatos = [j for j in suplentes if j.posicion == saliente.posicion]
    if not candidatos:
        print(f"No tienes suplentes disponibles de la posición {saliente.posicion}.")
        print("(Para cambiar cuántos jugadores hay por posición, cambia de formación.)")
        return
    entrante = elegir_jugador(candidatos, f"¿Qué suplente ({saliente.posicion}) entra en su lugar?")
    if entrante is None:
        return
    # Fijamos el once actual como manual y hacemos el cambio
    once = list(titulares)
    once[once.index(saliente)] = entrante
    equipo.once_manual = once
    print(f"Ahora {entrante.nombre} es titular y {saliente.nombre} pasa al banquillo.")


def menu_plantilla(equipo):
    while True:
        mostrar_plantilla_completa(equipo)
        print("\n1. Cambiar un titular por un suplente")
        print("2. Once automático (los mejores según su energía)")
        print("3. Volver")
        opcion = input("Elige una opción: ")
        if opcion == "1":
            cambiar_titular(equipo)
        elif opcion == "2":
            equipo.once_manual = []
            print("El once vuelve a elegirse automáticamente.")
        elif opcion == "3":
            break
        else:
            print("Opción no válida.")


def menu_formacion_tacticas(equipo):
    mostrar_alineacion(equipo)
    nombres = list(FORMACIONES.keys())
    print("\nFormaciones disponibles:")
    for i, nombre in enumerate(nombres, start=1):
        print(f"{i}. {nombre}")
    eleccion = input("Número de formación (Enter para dejarla como está): ")
    if eleccion.isdigit() and 1 <= int(eleccion) <= len(nombres):
        nueva = nombres[int(eleccion) - 1]
        if nueva != equipo.formacion:
            equipo.formacion = nueva
            equipo.once_manual = []   # el once manual ya no encaja con la nueva formación
            print(f"Formación cambiada a {equipo.formacion}")
            print("Se ha restablecido el once automático para ajustarlo a la nueva formación.")
            mostrar_alineacion(equipo)

    tacticas = list(TACTICAS.keys())
    print(f"\nTáctica actual: {equipo.tactica}")
    for i, nombre in enumerate(tacticas, start=1):
        print(f"{i}. {nombre}")
    eleccion = input("Número de táctica (Enter para dejarla como está): ")
    if eleccion.isdigit() and 1 <= int(eleccion) <= len(tacticas):
        equipo.tactica = tacticas[int(eleccion) - 1]
        print(f"Táctica cambiada a {equipo.tactica}")


def menu_equipo(equipo):
    while True:
        print(f"\n===== PLANTILLA, FORMACIÓN Y TÁCTICAS ({equipo.nombre}) =====")
        print("1. Ver la plantilla (titulares, suplentes y cansancio)")
        print("2. Cambiar formación y tácticas")
        print("3. Volver")
        opcion = input("Elige una opción: ")
        if opcion == "1":
            menu_plantilla(equipo)
        elif opcion == "2":
            menu_formacion_tacticas(equipo)
        elif opcion == "3":
            break
        else:
            print("Opción no válida.")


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