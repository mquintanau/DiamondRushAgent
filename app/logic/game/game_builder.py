from app.utils.world_repr import charTable 
from app.logic.game.player import Player
from app.logic.game.game import GameState

class GameBuilder():

    def __init__(self,map:list[list[str]],buttons_logic = {}):
        self.map = map
        self._static_map = None
        self._player = None
        self._goal = None
        self._rocks = []
        self._diamonds = []
        self._keys = []
        self._doors = []
        self._buttons = []
        self._bars = []
        self._holes = []
        self._traps = []
        self._activated_traps =[]
        self._deactivated_bars = []
        self.button_bar = buttons_logic

    def setup(self):
        for i, row in enumerate(self.map):
            for j, tile in enumerate(row):
                self._clasify(tile,(i,j))
        
        if len(self._buttons) == 1:
            self.button_bar[self._buttons[0]] = self._bars[0]

    def _clasify(self,char,pos):
        if char == charTable["player"]:
            self._player = Player(pos)
        elif char == charTable["goal"]:
            self._goal = pos
        elif char == charTable["rock"]:
            self._rocks.append(pos)
        elif char == charTable["rock_trap"]:
            self._rocks.append(pos)
            self._traps.append(pos)
        elif char == charTable["diamond"]:
            self._diamonds.append(pos)
        elif char == charTable["key"]:
            self._keys.append(pos)
        elif char == charTable["door"]:
            self._doors.append(pos)
        elif char == charTable["button"]:
            self._buttons.append(pos)
        elif char == charTable["bars"]:
            self._bars.append(pos)
        elif char == charTable["hole"]:
            self._holes.append(pos)
        elif char == charTable["trap"]:
            self._traps.append(pos)
        elif char == charTable["activated_trap"]:
            self._activated_traps.append(pos)
        elif char == charTable["player_key"]:
            self._player = Player(pos,has_key=True)
        elif char == charTable["rock_button"]:
            self._rocks.append(pos)
            self._buttons.append(pos)
        elif char == charTable["deactivated_bars"]:
            self._deactivated_bars.append(pos)
        elif char == charTable["rock_trap"]:
            self._rocks.append(pos)
            self._traps.append(pos)
        elif char == charTable["player_button"]:
            self._player = Player(pos)
            self._buttons.append(pos)
        elif char == charTable["rock_bars"]:
            self._rocks.append(pos)
            self._bars.append(pos)
        elif char == charTable["player_trap"]: 
            self._player = Player(pos)
            self._traps.append(pos)
        elif char == charTable["player_key_button"]:
            self._player = Player(pos,has_key=True)
            self._buttons.append(pos)
                
    def _set_static_map(self):

        self._static_map = [row[:] for row in self.map]
        for y, x in self._rocks:
            if self.map[y][x] == charTable["rock_trap"]:
                self._static_map[y][x] = charTable["trap"]
            else:
                self._static_map[y][x] = charTable["floor"]
        
        py, px = self._player.position
        self._static_map[py][px] = charTable["floor"]

    def build(self) -> GameState:
        self._set_static_map()
        return GameState(
            self._static_map,
            self._player,
            self._goal,
            self._rocks,
            self._diamonds,
            self._keys,
            self._doors,
            self._buttons,
            self._bars,
            self._holes,
            self.button_bar,
            self._traps,
            self._activated_traps,
            self._deactivated_bars
        )
