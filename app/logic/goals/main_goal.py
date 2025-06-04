from app.logic.game.game import GameState
from app.logic.game.game import GameState
from app.utils.world_repr import charTable
from collections import deque

def manhattan_distance(pos1: tuple[int, int], pos2: tuple[int, int]) -> int:
    """Calcula la distancia Manhattan entre dos posiciones (fila, columna)."""
    y1, x1 = pos1
    y2, x2 = pos2
    return abs(y1 - y2) + abs(x1 - x2)

def nearest_element_distance(start, goals:list, state:GameState,walls:set):
    """Calcula el elemento mas cercano de una lista y retorna su distnacia real y elemento"""
    visited = set()
    queue = deque([(start, 0)])

    while queue:
        current, cost = queue.popleft()
        if current in visited:
            continue
        visited.add(current)

        if current in goals:
            return cost, current

        for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            ny, nx = current[0] + dy, current[1] + dx
            next_pos = (ny, nx)
            if not (0 <= ny < len(state._static_map) and 0 <= nx < len(state._static_map[0])):
                continue

            if state._static_map[ny][nx] in walls:
                continue

            queue.append(((ny, nx), cost + 1))
    
    return 99999, None # No alcanzable

def costo_diamantes(state: GameState) -> int:
    """Calcula el costo aproximado para recolectar todos los diamantes"""
    if not state._diamonds:
        return 0
    
    player_pos = state._player.position
    remaining = set(state._diamonds)
    total_cost = 0
    current_pos = player_pos
    
    while remaining:
        # Encontrar el diamante más cercano al jugador o a la posición actual
        closest = min(remaining, key=lambda d: manhattan_distance(current_pos, d))
        dist, _ = nearest_element_distance(current_pos, [closest], state, state.walls)
        total_cost += dist
        current_pos = closest
        remaining.remove(closest)
    
    return total_cost

def costo_llave_puerta(state: GameState) -> int:
    """Calcula el costo para manejar llaves y puertas."""
    if not state._doors:
        return 0
    
    player_pos = state._player.position
    cost = 0
    
    # Si el jugador no tiene llave
    if not state._player.has_key:
        
        # Costo de ir por la llave más cercana
        dist_key, closest_key = nearest_element_distance(player_pos, state._keys, state, state.walls)
        cost += dist_key * 2  # Peso adicional
        
        # Asumir que luego debe ir a la puerta más cercana
        if closest_key:
            dist_door, _ = nearest_element_distance(closest_key, state._doors, state, state.walls)
            cost += dist_door
    else:
        # Costo de ir a la puerta más cercana
        dist_door, _ = nearest_element_distance(player_pos, state._doors, state, state.walls)
        cost += dist_door
    
    return cost

def costo_botones_rejas(state: GameState) -> int:
    """Costo para manejar botones y sus rejas asociadas."""
    if not state._buttons or not state._bars:
        return 0
    
    total_cost = 0
    player_pos = state._player.position
    
    
    for button_pos in state._buttons:
        # Costo de llegar al botón
        dist_button, _ = nearest_element_distance(player_pos, [button_pos], state, state.walls)
       
        rock_cost = 0
        
        dist_rock, closest_rock = nearest_element_distance(button_pos, state._rocks, state, state.walls)
        rock_cost = dist_rock * 2  # Peso adicional por mover roca
        
        # Costo de llevar roca al botón (desde su posición actual)
        dist_to_rock, _ = nearest_element_distance(player_pos, [closest_rock], state, state.walls)
        rock_cost += dist_to_rock
        
        # Costo de la reja asociada (si está cerrada)
        bar_pos = state.button_bar.get(button_pos)
        if bar_pos and state._static_map[bar_pos[0]][bar_pos[1]] == charTable["bars"]:
            # Priorizar si bloquea diamantes o la meta
            blocks_diamonds = any(
                nearest_element_distance(bar_pos, [d], state, state.walls)[0] < 99999
                for d in state._diamonds
            )
            blocks_goal = nearest_element_distance(bar_pos, [state._goal], state, state.walls)[0] < 99999
            
            if blocks_diamonds or blocks_goal:
                total_cost += (dist_button + rock_cost) * (3 if blocks_goal else 2)
    
    return total_cost

def costo_rocas_hoyos(state: GameState) -> int:
    """Costo para llenar hoyos con rocas."""
    if not state._holes or not state._rocks:
        return 0
    
    total_cost = 0
    used_rocks = set()
    
    for hole in state._holes:
        # Encontrar roca más cercana no usada
        available_rocks = [r for r in state._rocks if r not in used_rocks]
        if not available_rocks:
            break
            
        dist, closest_rock = nearest_element_distance(hole, available_rocks, state, state.walls)
        total_cost += dist
        used_rocks.add(closest_rock)
    
    # Penalización por hoyos sin rocas disponibles
    if len(used_rocks) < len(state._holes):
        total_cost += 20 * (len(state._holes) - len(used_rocks))
    
    return total_cost

def costo_meta(state: GameState) -> int:
    """Costo para llegar a la meta (solo aplicable si no hay diamantes)."""
    if state._diamonds:
        return 0
    
    dist, _ = nearest_element_distance(state._player.position, [state._goal], state, state.walls)
    return dist

class MainGoal:
    def completada(self, state: GameState) -> bool:
        return state._player.position == state._goal and not state._diamonds
    
    def heuristic(self, state: GameState) -> int:
        weights = {
            'diamonds': 1.5,    
            'keys': 2,        
            'buttons': 3,     
            'holes': 1,
            'goal': 0.5
        }
        
        return (
            weights['diamonds'] * costo_diamantes(state) +
            weights['keys'] * costo_llave_puerta(state) +
            weights['buttons'] * costo_botones_rejas(state) +
            weights['holes'] * costo_rocas_hoyos(state) +
            weights['goal'] * costo_meta(state)
        )