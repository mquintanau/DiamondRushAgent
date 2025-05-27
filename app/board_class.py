from __future__ import annotations
from app.board_constans import charTable
from copy import deepcopy

class DiamondRushBoard():

    def __init__(self, state: list[list[str]]):
        self.state = state
        self.player_char = charTable["player"]
        self.walls = ["wall","lava","hole","door","bars","lava"]

    def _check_moveable(self,tile: str)-> bool:
        for key in self.walls:
            if charTable.get(key) == tile:
                return False 
        return True

    def generar_siguientes_estados(self) -> list[DiamondRushBoard]:
        player_char = self.player_char
        board = self.state
        for i,row in enumerate(board):
            if player_char in row:
                player_pos = (i,row.index(player_char))
                break
        movements = [(1,0),(0,1),(-1,0),(0,-1)] #down, right, up, left

        next_board = []
        for move in movements:
            
            tile = (player_pos[0] + move[0],player_pos[1] + move[1])
            if not self._check_moveable(board[tile[0]][tile[1]]): continue

            board_copy = deepcopy(board)
            board_copy[player_pos[0]][player_pos[1]] = charTable["floor"] or board_copy[tile[0]][tile[1]]
            board_copy[tile[0]][tile[1]] = player_char
            next_board.append(DiamondRushBoard(board_copy))
        return next_board

    def generar_goal(self) -> DiamondRushBoard:
        board = self.state
        board_copy = deepcopy(board)
        for i ,row in enumerate(board):
            for j ,tile in enumerate(row):
                if tile == charTable["diamond"]:
                    board_copy[i][j] = charTable["any"]
                elif tile == charTable["goal"]:
                    board_copy[i][j] = charTable["player"]
        return DiamondRushBoard(board_copy)

    def _comparar_tableros(self, board: DiamondRushBoard) -> bool:
        board1 = self.state
        board2 = board.state

        for i,row in enumerate(board1):
            for j,_ in enumerate(row):
                if board1[i][j] == charTable["any"] or board2[i][j] == charTable["any"]:
                    continue
                if board1[i][j] != board2[i][j]:
                    return False

        return True
    
    def __eq__(self, value):
        if not isinstance(value,DiamondRushBoard):
            return False
        
        return self._comparar_tableros(value)
    
    def __str__(self):
        s = "   "
        for i in [i for i in range(len(self.state[0]))]:
            s += f"{i} "
        s += "\n"
        for i,row in enumerate(self.state):
                s+= f"{i:2d} "
                for tile in row:
                    s += f"{tile} "
                s += "\n"
        return s