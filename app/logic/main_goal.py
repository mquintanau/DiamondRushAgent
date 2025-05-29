from app.logic.game import GameState

def manhattan_distance(pos1: tuple[int, int], pos2: tuple[int, int]) -> int:
    """Calcula la distancia Manhattan entre dos posiciones (fila, columna)."""
    y1, x1 = pos1
    y2, x2 = pos2
    return abs(y1 - y2) + abs(x1 - x2)


class MainGoal:

    def completada(self,state: GameState) -> bool:
        return state.jugador_en_meta()
    
    def heuristic(self,state:GameState) -> int:
        dist_to_goal = manhattan_distance(state._player.position,state._goal)
        remaining_diamonds = len(state._diamonds)
        #rocks_on_buttons = state.rocks_on_buttons()

        # Penaliza estados con diamantes restantes
        h = dist_to_goal + remaining_diamonds * 10

        # Bonifica si hay rocas sobre botones
        #h -= rocks_on_buttons * 5

        # Penaliza puertas cerradas sin llave
        #if state.requires_key and not state.has_key:
        #    h += 50

        return h
