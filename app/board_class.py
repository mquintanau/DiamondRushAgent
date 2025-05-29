from __future__ import annotations
from app.board_constans import charTable
from copy import deepcopy

class Player:
    def __init__(self, position: tuple[int, int], has_key: bool = False):
        self.position = position
        self.has_key = has_key

    def copy(self):
        return Player(self.position,self.has_key)
    
    def __eq__(self, other):
        return isinstance(other, Player) and self.position == other.position and self.has_key == other.has_key

    def __hash__(self):
        return hash((self.position, self.has_key))

    def __repr__(self):
        return f"Player(pos={self.position}, key={self.has_key})"


SOLID = ["wall", "lava", "hole", "bars","door"]
class DiamondRushBoard():
    def __init__(self, state: list[list[str]], player: Player = None, rocks: list[tuple[int,int]] = None,static_map:list[list[str]] = None,goal:tuple[int,int] = None):
        self.map = state
        self.player = player or Player(self.obtener_posicion_jugador())
        self.rocks = rocks or self.obtener_posiciones_rocas()
        self.static_map = static_map or self.obtener_mapa_estatico()
        self.goal_pos = goal or self.obtener_pos_goal()
        self.walls = {charTable[k] for k in SOLID}

    def _check_moveable(self,pos)-> bool:
        i, j = pos
        if not (0 <= i < len(self.static_map) and 0 <= j < len(self.static_map[0])):
            return False
        if self.static_map[i][j] in self.walls:
            return False
        if pos in self.rocks: return False
        if pos == self.goal_pos and self.contar_diamantes() != 0:
            return False
        return True

    def obtener_posicion_jugador(self) -> tuple[int,int]:
        player = charTable["player"]
        for i,row in enumerate(self.map):
            if player not in row: continue
            return (i,row.index(player))
    
    def obtener_posiciones_rocas(self) -> list[tuple[int,int,str]]:
        rocks_char = [charTable["rock"],charTable["rock_trap"]]
        lista = []
        for i, row in enumerate(self.map):
            for j, tile in enumerate(row):
                if tile in rocks_char:
                    lista.append((i,j))
        return lista
    
    def obtener_pos_goal(self):
        for i, row in enumerate(self.static_map):
            for j, tile, in enumerate(row):
                if tile == charTable["goal"]:
                    return (i,j)
                
    def obtener_mapa_estatico(self):
        new_map = [row[:] for row in self.map]
        for y, x in self.rocks:
            if self.map[y][x] == charTable["rock_trap"]:
                new_map[y][x] = charTable["trap"]
            else:
                new_map[y][x] = charTable["floor"]
        
        py, px = self.player.position
        new_map[py][px] = charTable["floor"]
        return new_map
    
    def actualizar_mapa_visible(self) -> list[list[str]]:
        # Copia del mapa estático
        visible_map = [row[:] for row in self.static_map]

        # Añadir las rocas
        for y, x in self.rocks:
            if self.static_map[y][x] == charTable["trap"]:
                visible_map[y][x] = charTable["rock_trap"]
            else:
                visible_map[y][x] = charTable["rock"]

        # Añadir al jugador
        py, px = self.player.position
        visible_map[py][px] = charTable["player"]

        self.map = visible_map

    def contar_diamantes(self):
        c = 0
        for row in self.static_map:
            for tile in row:
                if tile == charTable["diamond"]:
                    c += 1

        return c

    def jugador_en_meta(self) -> bool:
        return self.player.position == self.goal_pos
    def mover_jugador(self,direction:str) -> DiamondRushBoard:
        directions = {
            'up': (-1, 0),
            'down': (1, 0),
            'left': (0, -1),
            'right': (0, 1)
        }

        if direction not in directions:
            return self  # dirección inválida

        dy, dx = directions[direction]
        py, px = self.player.position
        ny, nx = py + dy, px + dx
        next_pos = (ny, nx)

        new_rocks = self.rocks.copy()
        new_player = self.player.copy()
        new_static_map = deepcopy(self.static_map)
        #Verificar piedras
        if next_pos in self.rocks:
            ry, rx = ny + dy, nx + dx
            if self._check_moveable((ry, rx)):
                new_rocks.remove(next_pos)
                new_rocks.append((ry, rx))
                new_player.position = next_pos
            elif self.static_map[ry][rx] == charTable["hole"]:
                new_static_map[ry][rx] = charTable["floor"]
                new_player.position = next_pos
                new_rocks.remove(next_pos)
            #Verificar diamantes
            if self.static_map[ny][nx] == charTable["diamond"]:
                new_static_map [ny][nx] = charTable["floor"]

        elif self.static_map[ny][nx] == charTable["door"]:
            if self.player.has_key:
                new_static_map[ny][nx] = charTable["floor"]
                new_player.position = next_pos
                new_player.has_key = False
        elif self._check_moveable(next_pos):
            #Verificar diamantes

            if self.static_map[ny][nx] == charTable["diamond"]:
                new_static_map [ny][nx] = charTable["floor"]
            
            if self.static_map[py][px] == charTable["trap"]:
                new_static_map [py][px] = charTable["wall"]
            
            if self.static_map[ny][nx] == charTable["key"] and not self.player.has_key:
                new_static_map [ny][nx] = charTable["floor"]
                new_player.has_key = True
            new_player.position = next_pos
        
        if new_player.position == self.player.position:
            return self
        
        r = DiamondRushBoard(
            state=new_static_map,  # reconstruye desde static_map
            player=new_player,
            rocks=new_rocks,
            static_map=new_static_map
        )
        r.actualizar_mapa_visible()
        return r

    def __eq__(self, other):
        return isinstance(other, DiamondRushBoard) and self.map == other.map and self.player == other.player
    
    def __hash__(self):
        return hash((tuple(tuple(row) for row in self.map), self.player))
    
    def __str__(self):
        header = "   " + " ".join(str(i) for i in range(len(self.map[0])))
        rows = "\n".join(f"{i:2d} " + " ".join(row) for i, row in enumerate(self.map))
        return f"{header}\n{rows}\n{self.player}\ngoal={self.goal_pos}\nrocks={self.rocks}"