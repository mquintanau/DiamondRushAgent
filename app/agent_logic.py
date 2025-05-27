from app.board_constans import *
from app.sprite_indentifier import imprimir_board_ascci
from copy import deepcopy

player_char = charTable["player"]
walls = ["wall","lava","hole","door","bars","lava"]

def check_moveable(tile: str)-> bool:
    for key in walls:
        if charTable.get(key) == tile:
            return False 
    return True

def generar_siguientes_estados(board: list[list[str]]) -> list[list[list[str]]]:
    player_char = charTable["player"]
    for i,row in enumerate(board):
        if player_char in row:
            player_pos = (i,row.index(player_char))
            break
    movements = [(1,0),(0,1),(-1,0),(0,-1)] #down, right, up, left

    next_board = []
    for move in movements:
        
        tile = (player_pos[0] + move[0],player_pos[1] + move[1])
        if not check_moveable(board[tile[0]][tile[1]]): continue

        board_copy = deepcopy(board)
        board_copy[player_pos[0]][player_pos[1]] = charTable["floor"] or board_copy[tile[0]][tile[1]]
        board_copy[tile[0]][tile[1]] = player_char
        next_board.append(board_copy)
    return next_board