from app.window import DiamondRushWindow
from app.sprite_indentifier import obtener_nivel_ascci, imprimir_board_ascci
from time import sleep
import os
from app.constants import TEMP, CURRENT_LEVEL_IMAGE
from app.agent_logic import generar_siguientes_estados
nivel_a_jugar = 15
open_game = True
window = None
if open_game:
#Abrir el juego
    window = DiamondRushWindow()
    window.abrir_juego(nivel_a_jugar)
    sleep(3)
    #Tomar pantallazo para saber nivel
    os.makedirs(TEMP,exist_ok=True)
    window.take_screenshot(CURRENT_LEVEL_IMAGE)

#Obtener matriz de estado inicial
board = obtener_nivel_ascci(CURRENT_LEVEL_IMAGE)
print("Initial_state")
imprimir_board_ascci(board)
nex = generar_siguientes_estados(board)

print("posibles: ",len(nex))
for b in nex:
    imprimir_board_ascci(b)
while True:
    try:
        sleep(1000)
        
        break
    except KeyboardInterrupt:
        if window: window.cerrar_ventana()
        break