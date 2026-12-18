import juego as J
J.ARCHIVO_PARTIDA = "prueba.sav"   # no toca tu partida
import interfaz

app = interfaz.App()
while not app.juego.temporada_terminada():
    app.juego.avanzar_dia()
app.actualizar()
interfaz.hay_partida_guardada = lambda: False
app.guardar = lambda: None
app.mainloop()