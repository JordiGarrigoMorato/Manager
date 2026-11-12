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

AMARILLAS_PARA_SANCION = 5   # amarillas acumuladas en la temporada para ser sancionado
PROB_AMARILLA = 0.15         # probabilidad de que un titular vea amarilla en un partido
PROB_ROJA = 0.01             # probabilidad de roja directa

CANSANCIO_PARTIDO = 30       # energía que pierde un titular al jugar un partido
RECUPERACION_DIARIA = 10     # energía que recupera cada jugador por cada día de descanso
DESCANSO_MIN = 1             # mínimo de días de descanso entre dos jornadas
DESCANSO_MAX = 4             # máximo de días de descanso entre dos jornadas

MAX_CAMBIOS = 5              # cambios permitidos por equipo en un partido
VELOCIDAD = 0.15             # segundos reales que dura cada minuto de partido
MINUTOS_CAMBIO_IA = [45, 63, 81]  # minutos en que los equipos de la IA hacen cambios

DIAS_SEMANA = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun",
         "jul", "ago", "sep", "oct", "nov", "dic"]

NOMBRES = ["Carlos", "Luis", "Pablo", "Javier", "Miguel", "David",
           "Sergio", "Álvaro", "Diego", "Marcos", "Iván", "Raúl"]
APELLIDOS = ["Ruiz", "Gómez", "Torres", "Martín", "López", "Sánchez",
             "Pérez", "Romero", "Navarro", "Díaz", "Vega", "Ortiz"]