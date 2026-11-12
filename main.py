from datetime import date

from modelos import generar_equipo, generar_mercado
from calendario import (generar_calendario, generar_dias, mostrar_calendario,
                        descripcion_proximo_dia, dia_descanso, jugar_jornada,
                        formatear_fecha)
from liga import (mostrar_clasificacion, mostrar_fuerzas,
                  menu_cambio_club, preparar_nueva_temporada)
from menus import mostrar_menu, menu_mercado, menu_equipo


def main():
    nombres_equipos = ["Mi FC", "Real Norte", "Atlético Sur", "Deportivo Este"]
    liga = [generar_equipo(nombre) for nombre in nombres_equipos]

    mi_equipo = liga[0]
    calendario = generar_calendario(liga)
    jornada_actual = 0
    temporada = 1
    mercado = generar_mercado()

    dias = generar_dias(calendario, date(2025 + temporada, 8, 15))
    dia_actual = 0
    resultados = {}   # número de jornada -> resultados de esa jornada

    while True:
        proximo = descripcion_proximo_dia(dias, dia_actual, calendario, mi_equipo)
        opcion = mostrar_menu(temporada, jornada_actual, len(calendario), proximo)

        if opcion == "1":
            mi_equipo.mostrar_plantilla()

        elif opcion == "2":
            if dia_actual < len(dias):
                fecha, idx = dias[dia_actual]
                if idx is None:
                    dia_descanso(liga, mi_equipo, fecha)
                else:
                    print(f"\n=== Jornada {idx + 1} · {formatear_fecha(fecha)} ===")
                    resultados[idx] = jugar_jornada(calendario[idx], mi_equipo)
                    jornada_actual += 1
                dia_actual += 1
                if dia_actual == len(dias):
                    print("\n¡La temporada ha terminado!")
                    mostrar_clasificacion(liga)
            else:
                print("La temporada ya ha terminado. Usa la opción 7 para pasar a la siguiente.")

        elif opcion == "3":
            mostrar_calendario(dias, dia_actual, calendario, mi_equipo, resultados)

        elif opcion == "4":
            mostrar_clasificacion(liga)

        elif opcion == "5":
            mostrar_fuerzas(liga)

        elif opcion == "6":
            menu_mercado(mi_equipo, mercado)

        elif opcion == "7":
            if dia_actual < len(dias):
                print("La temporada aún no ha terminado.")
            else:
                mi_equipo = menu_cambio_club(liga, mi_equipo)
                preparar_nueva_temporada(liga, mi_equipo)
                temporada += 1
                calendario = generar_calendario(liga)
                jornada_actual = 0
                dias = generar_dias(calendario, date(2025 + temporada, 8, 15))
                dia_actual = 0
                resultados = {}
                mercado = generar_mercado()
                print(f"\n=== Comienza la temporada {temporada} ===")

        elif opcion == "8":
            menu_equipo(mi_equipo)

        elif opcion == "9":
            print("¡Hasta pronto, míster!")
            break

        else:
            print("Opción no válida.")


if __name__ == "__main__":
    main()