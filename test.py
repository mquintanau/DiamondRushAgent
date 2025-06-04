from app.render.window import DiamondRushWindow
from time import sleep
from app.utils.constants import *
from app.utils.sprite_handler import SpriteManager
from app.utils.image_handler import cortar_celdas, guardar_imagen
from app.logic.game.game_builder import GameBuilder
from app.logic.graph_search import TreeSearch
import keyboard

a = SpriteManager(SPRITES_PATH,SPECIAL_SPRITES_PATH)
a.cargar_sprites()
window = DiamondRushWindow()
window.abrir_juego(nivel=15)

def cortar():
    while True:
        if keyboard.is_pressed('esc') :
            break
        if keyboard.is_pressed('s'):
            print("Extrayendo Sprites")
            window.take_screenshot("imagen.png")
            imgs = cortar_celdas("imagen.png")
            for i,img in enumerate(imgs):
                for j,im in enumerate(img):
                    guardar_imagen(im,f"fix/sprite {i}{j}.png")
            sleep(2)
        sleep(0.1)

def probar_matrix():
    sleep(2)
    window.take_screenshot(CURRENT_LEVEL_IMAGE_PATH)
    matrix = a.obtener_nivel_ascii(CURRENT_LEVEL_IMAGE_PATH)
    for row in matrix:
        print(row)

def probar_state():
    sleep(2)
    window.take_screenshot(CURRENT_LEVEL_IMAGE_PATH)
    matrix = a.obtener_nivel_ascii(CURRENT_LEVEL_IMAGE_PATH)
    builder = GameBuilder(matrix)
    builder.setup()
    print(builder.build())

cortar()