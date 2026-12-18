import juego as J
import interfaz

J.PROBABILIDAD_OFERTA = 1.0   # ofertas casi en cada jornada, solo para esta prueba


def inicio(self):
    # Salta el menú de elegir club y no guarda nada
    self.partida_lista = False
    self.actualizar()


interfaz.App.inicio = inicio

app = interfaz.App()
for _ in range(8):
    app.juego.avanzar_dia()
app.actualizar()
app.mainloop()