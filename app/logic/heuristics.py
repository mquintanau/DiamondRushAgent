from app.logic.game import GameState
from app.logic.tree_search import TreeSearch
from app.utils.world_repr import charTable

COOKIES = {}

def heuristic(state: GameState) -> float:
        score = 0
        player_pos = state._player.position
        actual_items = len(state._doors) + len(state._keys) + len(state._diamonds)
        if COOKIES.get("items",-1) == actual_items + 1:
            COOKIES["items"] = actual_items
            return -100000
        COOKIES["items"] = actual_items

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
            score += 20 * (len(state._diamonds))  # penaliza diamantes restantes

        # 4. Llaves y puertas
        if state._doors:
            if not state._player.has_key and state._keys:
                nearest_key_dist = TreeSearch.nearby_element_dist(state,state._keys)
                score += nearest_key_dist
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

def heuristic43(state: GameState) -> float:
    score = 0
    player_pos = state._player.position
    dist_cache: dict[tuple[int, int], int] = {}

    def get_dist(dest: tuple[int, int]) -> float:
        if dest not in dist_cache:
            dist = TreeSearch.shortest_path_distance(state, dest)
            dist_cache[dest] = dist if dist is not None else 999  # penaliza inalcanzables
        return dist_cache[dest]

    # 3. Diamantes
    if state._diamonds:
        nearest_diamond = min(state._diamonds, key=lambda d: get_dist(d))
        score += get_dist(nearest_diamond)
        score += 5 * (len(state._diamonds) - 1)  # penaliza diamantes restantes

    # 4. Llaves y puertas
    if state._doors:
        if not state._player.has_key and state._keys:
            nearest_key = min(state._keys, key=lambda k: get_dist(k))
            score += get_dist(nearest_key)
        for door in state._doors:
            if not state._player.has_key:
                score += 5  # penaliza no tener llave
            else:
                score += get_dist(door)

    # 5. Meta
    if not state._diamonds:  # solo puedes llegar a meta si recogiste diamantes
        score += get_dist(state._goal)

    return score
