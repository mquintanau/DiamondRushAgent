import keyboard
from time import sleep
from app.logic.game.game_builder import GameBuilder
from app.utils.sprite_handler import SpriteManager
from app.utils.constants import SPRITES_PATH,SPECIAL_SPRITES_PATH

def main():
    nivel = 10
    spriteMan = SpriteManager(SPRITES_PATH,SPECIAL_SPRITES_PATH)
    spriteMan.cargar_sprites()
    ascii = spriteMan.obtener_nivel_ascii(f"assets/levels/level {nivel}.png")
    for row in ascii:
        print(row)
    builder = GameBuilder(ascii)
    builder.setup()
    gameState = builder.build()
    #gameState.button_bar = {(11, 4): (11, 6), (11, 1): (7, 3), (7, 8): (4, 2), (8, 4): (5, 7)} #14
    #gameState.button_bar = {(5, 1): (5, 4), (7, 8): (8, 2), (12, 5): (11, 7)} #9
    #gameState.button_bar = {(5, 4): (5, 2), (5, 7): (4, 8), (9, 8): (5, 5)}
    print("Controles: Flechas o WASD para mover, Q para salir.\n")
    print(gameState)
    while True:
        sleep(0.1)  # evita consumir CPU

        if keyboard.is_pressed('q'):
            print("Saliendo del juego.")
            break

        direction = None
        if keyboard.is_pressed('up') or keyboard.is_pressed('w'):
            direction = 'up'
        elif keyboard.is_pressed('down') or keyboard.is_pressed('s'):
            direction = 'down'
        elif keyboard.is_pressed('left') or keyboard.is_pressed('a'):
            direction = 'left'
        elif keyboard.is_pressed('right') or keyboard.is_pressed('d'):
            direction = 'right'

        if direction:
            gameState = gameState.mover_jugador(direction)
            print("\033c", end="")  # limpia pantalla
            print(gameState)
            """for row in gameState._static_map:
                print(row)"""
        
        if gameState._player.position == gameState._goal:
            print("Ganaste!")
            break

if __name__ == "__main__":
    main()