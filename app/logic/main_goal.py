from app.logic.game import GameState
from app.logic.game import GameState
from app.utils.world_repr import charTable
from collections import deque

def manhattan_distance(pos1: tuple[int, int], pos2: tuple[int, int]) -> int:
    """Calcula la distancia Manhattan entre dos posiciones (fila, columna)."""
    y1, x1 = pos1
    y2, x2 = pos2
    return abs(y1 - y2) + abs(x1 - x2)

def nearest_element_distance(start, goals:list, state:GameState,walls:set):
    visited = set()
    queue = deque([(start, 0)])

    while queue:
        current, cost = queue.popleft()
        if current in visited:
            continue
        visited.add(current)

        if current in goals:
            return cost

        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            ny, nx = current[0] + dy, current[1] + dx
            next_pos = (ny, nx)
            if not (0 <= ny < len(state._static_map) and 0 <= nx < len(state._static_map[0])):
                continue

            if state._static_map[ny][nx] in walls:
                continue

            queue.append(((ny, nx), cost + 1))
    
    return 99999 # No alcanzable

def costo_diamantes(state: GameState):
    if not state._diamonds:
        return 0

    player_pos = state._player.position
    diamantes = state._diamonds.copy()
    costo = 0
    actual = player_pos
    walls = state.walls.difference({charTable["hole"], charTable["door"]})

    while diamantes:
        distancias= [(d, nearest_element_distance(actual, [d], state, walls)) for d in diamantes]
        d_min, d_valor = min(distancias, key=lambda x: x[1])
        costo += d_valor
        actual = d_min
        diamantes.remove(d_min)

    return costo

def costo_rocas_hoyos_botones(state: GameState):
    if not state._holes or not state._rocks:
        return 0

    hoyos = state._holes.copy() + state._buttons.copy()
    rocas = state._rocks.copy()
    costo = 0
    walls = state.walls.difference({charTable["hole"], charTable["rock"]})
    usados = set()

    for hole in hoyos:
        dists = [(rock, manhattan_distance(hole, rock)) 
                 for rock in rocas if rock not in usados]
        if not dists:
            continue
        r_min, d_min = min(dists, key=lambda x: x[1])
        costo += d_min
        usados.add(r_min)

    return costo

def costo_llave_puerta(state: GameState):
    if not state._doors:
        return 0

    walls = state.walls.difference({charTable["hole"], charTable["door"]})
    player_pos = state._player.position

    if not state._player.has_key:
        if not state._keys:
            return float('inf')
        dist_llaves = [nearest_element_distance(player_pos, [k], state, walls) for k in state._keys]
        return min(dist_llaves)
    else:
        dist_puertas = [nearest_element_distance(player_pos, [d], state, walls) for d in state._doors]
        return min(dist_puertas) if dist_puertas else 0
    
def costo_activar_botones(state:GameState):
    if not hasattr(state, '_holes'):
        state._holes = []
    objetivos = state._buttons + state._holes
    if not objetivos or not state._rocks:
        return 0

    total = 0
    usados = set()
    for objetivo in objetivos:
        distancias = [
            nearest_element_distance(roca, [objetivo], state,state.walls)
            for roca in state._rocks if roca not in usados
        ]

        distancias, roca = nearest_element_distance(objetivo,set(state._rocks).difference(usados),state,state.walls)
        if distancias:
            #mejor = min(distancias)
            mejor = distancias
            total += mejor
            roca_idx = roca
            usados.add(state._rocks[roca_idx])
    return total

def costo_meta(state: GameState):
    if not state._diamonds:
        return nearest_element_distance(state._player.position, [state._goal], state, set(state.walls))
    return 0


class MainGoal:
    
    def __init__(self, h):
        self.heuristicFunc = h 

    def completada(self,state: GameState) -> bool:
        return state._player.position == state._goal
    
    def heuristic(self,state: GameState) -> int:
        return (
            1 * costo_diamantes(state) +
            1 * costo_llave_puerta(state) +
            1 * costo_rocas_hoyos_botones(state) +
            #1 * costo_activar_botones(state) +
            0.5 * costo_meta(state)
        )