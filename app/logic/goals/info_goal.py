from app.logic.game.game import GameState

def manhattan_distance(pos1: tuple[int, int], pos2: tuple[int, int]) -> int:
    """Calcula la distancia Manhattan entre dos posiciones (fila, columna)."""
    y1, x1 = pos1
    y2, x2 = pos2
    return abs(y1 - y2) + abs(x1 - x2)

class PressButtonGoal:

    def __init__(self,button_cord):
        self.goal = button_cord

    def completada(self,state: GameState) -> bool:
        return state._player.position == self.goal or self.goal in state._rocks
    
    def heuristic(self,state: GameState) -> int:
        return manhattan_distance(state._player.position,self.goal)