import keyboard
from app.window import DiamondRushWindow
from app.sprite_indentifier import obtener_nivel_ascci
from time import sleep
import os
from app.constants import TEMP, CURRENT_LEVEL_IMAGE
from app.tree_search import TreeSearch, TreeNode
from app.board_class import DiamondRushBoard

nivel_a_jugar = 10
open_game = False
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
ascii = obtener_nivel_ascci(f"levels/Level {nivel_a_jugar}.png")
board = DiamondRushBoard(ascii)

print(board)
""" print("Initial_state")
print(board.generar_goal())

print("Searching...")

node = TreeSearch.aAsterisk(board,lambda x :1,board.generar_goal(),True)
print(node.parent.state)
print("xd") """

while True:
    if keyboard.is_pressed('esc'):
        if window:
            window.cerrar_ventana()
        break
    sleep(0.1)