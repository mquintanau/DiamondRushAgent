import keyboard
from time import sleep
from app.logic.game_builder import GameBuilder
from app.utils.sprite_handler import SpriteManager
from app.utils.constants import SPRITES_PATH,SPECIAL_SPRITES_PATH

def main():
    nivel = 14
    spriteMan = SpriteManager(SPRITES_PATH,SPECIAL_SPRITES_PATH)
    spriteMan.cargar_sprites()
    ascii = spriteMan.obtener_nivel_ascii(f"assets/levels/level {nivel}.png")
    builder = GameBuilder(ascii)
    builder.setup()
    gameState = builder.build()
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
        
        if gameState.jugador_en_meta():
            print("Ganaste!")
            break

if __name__ == "__main__":
    main()