from diamondRushWindow import DiamondRushWindow
from time import sleep
import os
temp = "temp"
actualLevel = f"{temp}/actualLevel.png"
nivel = 20

#Abrir el juego
window = DiamondRushWindow()
window.abrir_juego(nivel)

#Tomar pantallazo para saber nivel
os.makedirs(temp,exist_ok=True)
window.takeScreenshot(actualLevel)

#Obtener matriz de estado inicial
