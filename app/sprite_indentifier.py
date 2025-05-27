import app.sprite_tools as st
import os
from app.constants import *
from app.board_constans import *

sprites = []
for sp in os.listdir(UNIQUE_DIR):
    actualSprite = os.path.join(UNIQUE_DIR,sp)
    if os.path.isfile(actualSprite):
        img = st.cargar_imagen(actualSprite,"L")
        sprites.append(img)

def obtener_nivel_ascci(imgPath) -> list[list[str]]:
    matrix = st.cortar_celdas(imgPath,color="L")
    board = []
    for row in matrix:
        boardRow = []
        for img in row:
            num_sprite = st.buscar_sprite_en_lista(img,sprites)
            tipo = spriteTable.get(str(num_sprite)) #pared .... lava
            if not tipo:
                boardRow.append(charTable["wall"]) #pared
            else:
                boardRow.append(charTable.get(tipo))
        board.append(boardRow)    

    return board