from __future__ import annotations
from app.utils.world_repr import charTable
from copy import deepcopy
from app.logic.game.player import Player

SOLID = ["wall", "lava", "hole","door","bars","rock"]

class GameState():
    def __init__(self, static_map: list[list[str]],
                player:Player, 
                goal:tuple[int,int],
                rocks: list[tuple[int,int]],
                diamonds: list[tuple[int,int]],
                keys: list[tuple[int,int]],
                doors: list[tuple[int,int]],
                buttons: list[tuple[int,int]],
                bars: list[tuple[int,int]],
                holes: list[tuple[int,int]],
                button_bar: dict[tuple[int,int],tuple[int,int]],
                traps: list[tuple[int,int]],
                activated_traps:list[tuple[int,int]],
                deactivated_bars:list[tuple[int,int]]):
        
        self._static_map = static_map
        self._player = player
        self._goal = goal
        self._rocks = rocks
        self._diamonds = diamonds
        self._keys = keys
        self._doors = doors
        self._buttons = buttons
        self._bars = bars
        self._holes = holes
        self._traps = traps
        self._deactivated_bars = deactivated_bars

        self.activated_traps = activated_traps
        self.button_bar = button_bar #Almacena la logica de que boton abre que puerta

        self.walls = {charTable[key] for key in SOLID}

    def _check_moveable(self,pos)-> bool:
        i, j = pos
        if not (0 <= i < len(self._static_map) and 0 <= j < len(self._static_map[0])):
            return False
        if self._static_map[i][j] in self.walls:
            return False
        
        if pos in self._rocks: return False

        if pos in self.activated_traps: return False

        if pos in self._bars:return False
        
        #Si todos los diamantes fueron recogidos puedo entrar a la meta
        if pos == self._goal and len(self._diamonds):
            return False
        
        return True

    
    def mover_jugador(self, direction: str) -> GameState:
        directions = {
            'up': (-1, 0),
            'down': (1, 0),
            'left': (0, -1),
            'right': (0, 1)
        }

        if direction not in directions:
            return self  # dirección inválida

        dy, dx = directions[direction]
        py, px = self._player.position
        ny, nx = py + dy, px + dx
        next_pos = (ny, nx)

        new_holes = self._holes.copy()
        new_rocks = self._rocks.copy()
        new_diamonds = self._diamonds.copy()
        new_keys = self._keys.copy()
        new_doors = self._doors.copy()
        new_buttons = self._buttons.copy()
        new_bars = self._bars.copy()
        new_player = self._player.copy()
        new_static_map = deepcopy(self._static_map)
        new_traps = self._traps.copy()
        new_activated_traps = self.activated_traps.copy()
        new_deactivated_bars = self._deactivated_bars.copy()

        if next_pos in self._rocks and next_pos not in self._bars:
            ry, rx = ny + dy, nx + dx
            if self._check_moveable((ry, rx)):
                # Empujar piedra
                new_rocks.remove(next_pos)
                new_rocks.append((ry, rx))
                new_player.position = next_pos
                if next_pos in new_diamonds:
                    new_diamonds.remove(next_pos)
                    new_static_map[ny][nx] = charTable["floor"]

                # Si la piedra pisa un boton
                if (ry,rx) in self._buttons:
                    bar_to_open = self.button_bar.get((ry,rx))
                    if bar_to_open:
                        new_deactivated_bars.append(bar_to_open)
                        new_bars.remove(bar_to_open)
                        y, x = bar_to_open
                        new_static_map[y][x] = charTable["floor"]
                # Si la piedra suelta un boton
                # Si suelto un boton
                """if next_pos in self._buttons:
                    bar_to_open = self.button_bar.get(next_pos)
                    if bar_to_open:
                        new_deactivated_bars.append(bar_to_open)
                        new_bars.remove(bar_to_open)
                        y, x = bar_to_open
                        new_static_map[y][x] = charTable["floor"]"""
                # Si suelto un boton
                if (py, px) in self._buttons:
                    bar_to_close = self.button_bar.get((py,px))
                    if bar_to_close:
                        new_deactivated_bars.remove(bar_to_close)
                        new_bars.append(bar_to_close)
                        y, x = bar_to_close
                        new_static_map[y][x] = charTable["bars"]

            elif (0 <= ry < len(new_static_map) and 0 <= rx < len(new_static_map[0]) and
                  new_static_map[ry][rx] == charTable["hole"]):
                # Piedra cae en hoyo
                new_static_map[ry][rx] = charTable["floor"]
                new_player.position = next_pos
                new_rocks.remove(next_pos)
                new_holes.remove((ry,rx))
            # Si la piedra no puede moverse, no mueve el jugador
            else:
                return self
            # Si estaba sobre trampa, cambiarla a pared
            if (py,px) in self._traps:
                new_static_map[py][px] = charTable["activated_trap"]
                new_activated_traps.append((py,px))
                new_traps.remove((py,px))

            
            # Verificar diamantes no es necesario aquí porque no hay diamante en posición de roca

        elif self._static_map[ny][nx] == charTable["door"]:
            if self._player.has_key:
                new_static_map[ny][nx] = charTable["floor"]
                new_player.position = next_pos
                new_player.has_key = False
                # Quitar puerta
                if next_pos in new_doors:
                    new_doors.remove(next_pos)
            else:
                # No puede pasar la puerta sin llave
                return self
        elif self._check_moveable(next_pos):
            # Verificar diamantes
            if next_pos in new_diamonds:
                new_diamonds.remove(next_pos)
                new_static_map[ny][nx] = charTable["floor"]

            # Verificar llave
            if next_pos in new_keys and not self._player.has_key:
                new_keys.remove(next_pos)
                new_static_map[ny][nx] = charTable["floor"]
                new_player.has_key = True

            # Si estaba sobre trampa, cambiarla a pared
            if (py,px) in self._traps:
                new_static_map[py][px] = charTable["activated_trap"]
                new_activated_traps.append((py,px))
                new_traps.remove((py,px))

            # Si piso un boton
            if next_pos in self._buttons:
                bar_to_open = self.button_bar.get(next_pos)
                if bar_to_open:
                    new_deactivated_bars.append(bar_to_open)
                    new_bars.remove(bar_to_open)
                    y, x = bar_to_open
                    new_static_map[y][x] = charTable["floor"]
            # Si suelto un boton
            if (py, px) in self._buttons:
                bar_to_close = self.button_bar.get((py,px))
                if bar_to_close:
                    new_deactivated_bars.remove(bar_to_close)
                    new_bars.append(bar_to_close)
                    y, x = bar_to_close
                    new_static_map[y][x] = charTable["bars"]

            # Actualizar posición jugador
            new_player.position = next_pos

        else:
            # No se puede mover, retorna el estado igual
            return self

        # Retornar nuevo estado con los atributos actualizados
        return GameState(
            static_map=new_static_map,
            player=new_player,
            goal=self._goal,
            rocks=new_rocks,
            diamonds=new_diamonds,
            keys=new_keys,
            doors=new_doors,
            buttons=new_buttons,
            bars=new_bars,
            holes=new_holes,
            button_bar=self.button_bar,
            traps=new_traps,
            activated_traps=new_activated_traps,
            deactivated_bars= new_deactivated_bars
        )

    def generar_posibles_estados(self) -> list[GameState]:
        directions = ["up","down","right","left"]
        new_states = []
        for d in directions:
            state = self.mover_jugador(d)
            if state is not self:
                new_states.append(state)
        return new_states
    
    def __eq__(self, other):
        if not isinstance(other, GameState):
            return False
        return (self._static_map == other._static_map and
                self._player == other._player and
                self._goal == other._goal and
                self._rocks == other._rocks and
                self._diamonds == other._diamonds and
                self._keys == other._keys and
                self._doors == other._doors and
                self._buttons == other._buttons and
                self._bars == other._bars and
                self._holes == other._holes)

    def __hash__(self):
        # Usamos tuplas inmutables para hacer hash
        return hash((
            tuple(tuple(row) for row in self._static_map),
            self._player,
            self._goal,
            tuple(self._rocks),
            tuple(self._diamonds),
            tuple(self._keys),
            tuple(self._doors),
            tuple(self._buttons),
            tuple(self._bars),
            tuple(self._holes),
            tuple(self._traps),
            tuple(self.activated_traps)
        ))

    def __str__(self):
        height = len(self._static_map)
        width = len(self._static_map[0]) if height > 0 else 0

        # Crear una copia del mapa base para visualizar
        display_map = [row[:] for row in self._static_map]

        # Colocar las entidades sobre el mapa base (respetando prioridad visual)
        for y, x in self._buttons:
            display_map[y][x] = charTable["button"]

        for y, x in self._bars:
            display_map[y][x] = charTable["bars"]

        for y, x in self._rocks:
            display_map[y][x] = charTable["rock"]

        for y, x in self._diamonds:
            display_map[y][x] = charTable["diamond"]

        for y, x in self._keys:
            display_map[y][x] = charTable["key"]

        for y, x in self._doors:
            display_map[y][x] = charTable["door"]

        

        gy, gx = self._goal
        display_map[gy][gx] = charTable["goal"]

        py, px = self._player.position
        display_map[py][px] = charTable["player"]

        # Construir string con encabezado e índices
        header = "   " + " ".join(str(i) for i in range(width))
        rows = "\n".join(
            f"{i:2d} " + " ".join(display_map[i]) for i in range(height)
        )

        return (
            f"{header}\n"
            f"{rows}\n"
            f"Player: {self._player}\n"
            f"Goal: {self._goal}\n"
            f"Rocks: {self._rocks}\n"
            f"Diamonds: {self._diamonds}\n"
            f"Keys: {self._keys}\n"
            f"Doors: {self._doors}\n"
            f"Buttons: {self._buttons}\n"
            f"Bars: {self._bars}\n"
            f"Holes: {self._holes}\n"
            f"Traps: {self._traps}\n"
            f"Traps_Active: {self.activated_traps}\n"
            f"Button_Bar:{self.button_bar}"
        )
