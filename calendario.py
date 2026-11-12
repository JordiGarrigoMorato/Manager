import random
from datetime import timedelta

from constantes import DESCANSO_MIN, DESCANSO_MAX, DIAS_SEMANA, MESES
from partido import simular_partido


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


def formatear_fecha(fecha):
    return f"{DIAS_SEMANA[fecha.weekday()]} {fecha.day:>2} {MESES[fecha.month - 1]}"


def generar_dias(jornadas, inicio):
    # Devuelve una lista de (fecha, número de jornada) o (fecha, None) si es día de descanso
    dias = []
    fecha = inicio
    for i in range(len(jornadas)):
        dias.append((fecha, i))
        fecha += timedelta(days=1)
        if i < len(jornadas) - 1:
            for _ in range(random.randint(DESCANSO_MIN, DESCANSO_MAX)):
                dias.append((fecha, None))
                fecha += timedelta(days=1)
    return dias


def mostrar_calendario(dias, dia_actual, jornadas, mi_equipo, resultados):
    print(f"\n===== CALENDARIO ({mi_equipo.nombre}) =====")
    print("✔ jugado   ► próximo día   ★ tu partido")
    for n, (fecha, idx) in enumerate(dias):
        if n < dia_actual:
            marca = "✔"
        elif n == dia_actual:
            marca = "►"
        else:
            marca = " "
        if idx is None:
            texto = "Descanso (los jugadores recuperan energía)"
        else:
            partes = []
            for local, visitante in jornadas[idx]:
                if idx in resultados:
                    gl, gv = resultados[idx][(local, visitante)]
                    t = f"{local.nombre} {gl}-{gv} {visitante.nombre}"
                else:
                    t = f"{local.nombre} vs {visitante.nombre}"
                if mi_equipo is local or mi_equipo is visitante:
                    t = "★ " + t
                partes.append(t)
            texto = f"Jornada {idx + 1}: " + " | ".join(partes)
        print(f" {marca} Día {n + 1:>2} · {formatear_fecha(fecha)} · {texto}")


def descripcion_proximo_dia(dias, dia_actual, jornadas, mi_equipo):
    if dia_actual >= len(dias):
        return "Temporada terminada"
    fecha, idx = dias[dia_actual]
    if idx is None:
        return f"{formatear_fecha(fecha)}: día de descanso"
    for local, visitante in jornadas[idx]:
        if mi_equipo is local:
            return f"{formatear_fecha(fecha)}: jornada {idx + 1}, juegas en casa contra {visitante.nombre}"
        if mi_equipo is visitante:
            return f"{formatear_fecha(fecha)}: jornada {idx + 1}, juegas fuera contra {local.nombre}"
    return f"{formatear_fecha(fecha)}: jornada {idx + 1}"


def media_energia(equipo):
    return sum(j.energia for j in equipo.plantilla) / len(equipo.plantilla)


def dia_descanso(liga, mi_equipo, fecha):
    antes = media_energia(mi_equipo)
    for equipo in liga:
        equipo.recuperar_energia()
    despues = media_energia(mi_equipo)
    print(f"\n=== {formatear_fecha(fecha)}: día de descanso ===")
    print(f"Energía media de tu plantilla: {antes:.0f}% → {despues:.0f}%")


def jugar_jornada(jornada, mi_equipo=None):
    resultados = {}
    for local, visitante in jornada:
        goles_local, goles_visitante = simular_partido(local, visitante, mi_equipo)
        local.registrar_resultado(goles_local, goles_visitante)
        visitante.registrar_resultado(goles_visitante, goles_local)
        resultados[(local, visitante)] = (goles_local, goles_visitante)
    return resultados