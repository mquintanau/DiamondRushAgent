from app.logic.game import GameState
from app.logic.tree_search import TreeSearch
from app.utils.world_repr import charTable

COOKIES = {}

def heuristic(state: GameState) -> float:
        score = 0
        player_pos = state._player.position
        

        # 1. Rocas en agujeros (hoyos ya eliminados del mapa, solo miramos piedras bloqueando)
        for rock in state._rocks:
            # Si hay un agujero cerca de la roca y está bloqueando camino
            nearby_holes = [
                (rock[0] + dy, rock[1] + dx)
                for dy, dx in [(-1,0),(1,0),(0,-1),(0,1)]
                if 0 <= rock[0]+dy < len(state._static_map) and 0 <= rock[1]+dx < len(state._static_map[0])
                and state._static_map[rock[0]+dy][rock[1]+dx] == charTable["hole"]
            ]
            if nearby_holes:
                dist = TreeSearch.nearby_element_dist(state, state._rocks)
                score += dist * 2  # más costoso porque implica empujar
        """
        # 2. Rocas en botones
        for button in state._buttons:
            # Si no hay roca sobre el botón
            if button not in state._rocks:
                # buscar la roca más cercana
                nearest_rock = min(state._rocks, key=lambda r: shortest_path_distance(state, r, button))
                dist_to_rock = shortest_path_distance(state, player_pos, nearest_rock)
                dist_to_button = shortest_path_distance(state, nearest_rock, button)
                score += dist_to_rock + dist_to_button"""

        # 3. Diamantes
        if state._diamonds:
            dist = TreeSearch.nearby_element_dist(state,state._diamonds)
            score += dist
            score += 100* (len(state._diamonds))  # penaliza diamantes restantes

        # 4. Llaves y puertas
        if state._doors:
            if not state._player.has_key and state._keys:
                nearest_key_dist = TreeSearch.nearby_element_dist(state,state._keys)
                score += nearest_key_dist * 10
            for door in state._doors:
                if not state._player.has_key:
                    score += 20  # penaliza no tener llave
                else:
                    score += TreeSearch.nearby_element_dist(state,state._doors)
                    score += 5 * (len(state._doors))
        
        """if state._keys and not state._player.has_key:
            dist = TreeSearch.nearby_element_dist(state,state._keys)
            score += dist 
        
        if state._player.has_key:
            dist = TreeSearch.nearby_element_dist(state,state._doors)
            score += dist*5"""


        # 5. Meta
        if not state._diamonds:  # solo puedes llegar a meta si recogiste diamantes
            score += TreeSearch.nearby_element_dist(state,[state._goal])

        return score

#
from collections import deque

def nearest_element_distance(start, goals, state:GameState,walls:set):
    """
    BFS que simula recoger una entidad (como diamante o llave) al llegar a una celda.
    """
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
            #if next_pos in state._rocks:
                #continue

            queue.append(((ny, nx), cost + 1))
    
    return 99999  # No alcanzable

def costo_diamantes(state:GameState):
    if not state._diamonds:
        return 0
    distancias = [
        nearest_element_distance(state._player.position, [d], state,state.walls.difference([charTable["hole"],charTable["door"]]))
        for d in state._diamonds
    ]

    return sum(distancias)
  

def costo_rocas_hoyos(state:GameState):
    costo = 0
    for hole in state._holes:
        dists_rock = [nearest_element_distance(hole,rock,state,state.walls.difference(charTable["hole"],charTable["rock"]))
                    for rock in state._rocks]
        costo += sum(dists_rock)

    return costo * len(state._holes)

def costo_llave_puerta(state:GameState):
    costo = 0
    if state._doors:
        if not state._player.has_key and state._keys:
            dist_llaves = [
                nearest_element_distance(state._player.position, [k], state,state.walls.difference([charTable["hole"],charTable["door"]]))
                for k in state._keys
            ]
            costo += sum(dist_llaves)
        else:
            dist_puertas = [nearest_element_distance(state._player.position, [p], state,state.walls.difference([charTable["hole"],charTable["door"]])) for p in state._doors]
            costo += sum(dist_puertas)
    return costo


def costo_meta(state:GameState):
    if not state._diamonds:
        return nearest_element_distance(state._player.position, [state._goal], state,set(state.walls))
    return 0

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
            nearest_element_distance(roca, [objetivo], state)
            for roca in state._rocks if roca not in usados
        ]
        if distancias:
            mejor = min(distancias)
            total += mejor
            roca_idx = distancias.index(mejor)
            usados.add(state._rocks[roca_idx])
    return total


def heuristic(state:GameState):
    
    return (
        costo_diamantes(state) +
        #costo_activar_botones(state) +
        costo_rocas_hoyos(state) +
        costo_llave_puerta(state) +
        costo_meta(state)
    )

#Esto lo sco gpt
def costo_diamantes(state):
    if not state._diamonds:
        return 0

    player_pos = state._player.position
    diamantes = state._diamonds.copy()
    costo = 0
    actual = player_pos
    walls = state.walls.difference({charTable["hole"], charTable["door"]})

    while diamantes:
        distancias = [(d, nearest_element_distance(actual, [d], state, walls)) for d in diamantes]
        d_min, d_valor = min(distancias, key=lambda x: x[1])
        costo += d_valor
        actual = d_min
        diamantes.remove(d_min)

    return costo

def costo_rocas_hoyos(state):
    if not state._holes or not state._rocks:
        return 0

    hoyos = state._holes.copy()
    rocas = state._rocks.copy()
    costo = 0
    walls = state.walls.difference({charTable["hole"], charTable["rock"]})
    usados = set()

    for hole in hoyos:
        dists = [(rock, nearest_element_distance(hole, [rock], state, walls)) 
                 for rock in rocas if rock not in usados]
        if not dists:
            continue
        r_min, d_min = min(dists, key=lambda x: x[1])
        costo += d_min
        usados.add(r_min)

    return costo

def costo_llave_puerta(state):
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

def costo_meta(state):
    if not state._diamonds:
        return nearest_element_distance(state._player.position, [state._goal], state, set(state.walls))
    return 0



def heuristic(state):
    return (
        2 * costo_diamantes(state) +
        2 * costo_llave_puerta(state) +
        1 * costo_rocas_hoyos(state) +
        0.5 * costo_meta(state)
    )

