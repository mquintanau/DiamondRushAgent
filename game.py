import keyboard
from time import sleep
from app.board_class import DiamondRushBoard 
from app.sprite_indentifier import obtener_nivel_ascci

nivel = 10
def main():
    # Crear el tablero
    board = DiamondRushBoard(obtener_nivel_ascci(f"levels/level {nivel}.png"))
    print("Controles: Flechas o WASD para mover, Q para salir.\n")
    print(board)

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
            board = board.mover_jugador(direction) or board
            print("\033c", end="")  # limpia pantalla
            print(board)
        
        if board.jugador_en_meta():
            print("Ganaste!")
            break

if __name__ == "__main__":
    main()