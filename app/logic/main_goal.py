from app.logic.game import GameState

def manhattan_distance(pos1: tuple[int, int], pos2: tuple[int, int]) -> int:
    """Calcula la distancia Manhattan entre dos posiciones (fila, columna)."""
    y1, x1 = pos1
    y2, x2 = pos2
    return abs(y1 - y2) + abs(x1 - x2)

class MainGoal:
    
    def __init__(self, h):
        self.heuristicFunc = h 

    def completada(self,state: GameState) -> bool:
        return state.jugador_en_meta()
    
    def heuristic(self,state: GameState) -> int:
        return self.heuristicFunc(state)