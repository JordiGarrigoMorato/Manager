import customtkinter as ctk

ctk.set_appearance_mode("dark")

ventana = ctk.CTk()
ventana.title("Manager de Fútbol")
ventana.geometry("900x600")

etiqueta = ctk.CTkLabel(ventana, text="¡Hola, míster!", font=("Arial", 28))
etiqueta.pack(pady=40)


def al_pulsar():
    etiqueta.configure(text="¡Funciona!")


boton = ctk.CTkButton(ventana, text="Pulsa aquí", command=al_pulsar)
boton.pack()

ventana.mainloop()