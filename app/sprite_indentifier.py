import app.sprite_tools as sg
import os
import json

sprites = []

#spriteTable = json.loads("Sprites/SpriteId-noWalls.json")
#charTable = json.loads("SpritesId.json")
charTable: dict = {}
spriteTable: dict = {}
with open('Sprites/CharTable.json', 'r') as f:
    charTable = json.load(f)

with open('Sprites/SpriteId-noWalls.json', 'r') as f:
    spriteTable = json.load(f)

for sp in os.listdir(sg.UNIQUE_DIR):
    actualSprite = os.path.join(sg.UNIQUE_DIR,sp)
    if os.path.isfile(actualSprite):
        img = sg.load_image(actualSprite,"L")
        sprites.append(img)


im = "temp/actualLevel.png"
matrix = sg.cortar_celdas(im,color="L")
board = []

for fila in matrix:
    boardRow = []
    for columna in fila:
        num_sprite = sg.spriteFind(columna,sprites)
        tipo = spriteTable.get(str(num_sprite)) #pared .... lava
        if not tipo:
            boardRow.append("■")
        else:
            boardRow.append(charTable.get(tipo))
    board.append(boardRow)
    
for row in board:
    for tile in row:
        print(tile,end=" ")
    print()


