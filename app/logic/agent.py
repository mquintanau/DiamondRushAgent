from app.render.window import DiamondRushWindow
from app.utils.constants import CURRENT_LEVEL_IMAGE_PATH, SPRITES_PATH, SPECIAL_SPRITES_PATH
from app.utils.sprite_handler import SpriteManager
from app.logic.game_builder import GameBuilder
from app.logic.game import GameState
from app.logic.tree_search import TreeSearch,TreeNode
from app.logic.main_goal import MainGoal
from time import sleep
from app.logic.heuristics import heuristic
import pyautogui,keyboard
class Agent:

    def __init__(self):

        self.window = DiamondRushWindow()
        self.sprite_manager = SpriteManager(SPRITES_PATH,SPECIAL_SPRITES_PATH)
        self.sprite_manager.cargar_sprites()
        self.current_image = CURRENT_LEVEL_IMAGE_PATH
        self.game_state : GameState = None
        self.solution = None
        self.steps = []
        self.moves = []
        self.nivel = 0

    def jugar_nivel(self, nivel: int, abrir_juego = True):
        try:    
            if abrir_juego: self.abrir_juego(nivel)
            self.nivel = nivel

            self.wait()
            self.set_game_state()
            self.buscar_solucion()
            self.obtener_movimientos()
            self.ejecutar_movimientos()
            self.stand_by()
        except KeyboardInterrupt:
            return

    def abrir_juego(self,nivel:int):
        self.window.abrir_juego(nivel)
        sleep(3) # Para que cargue correctamente el nivel
    
    def set_game_state(self):
        self.window.take_screenshot(self.current_image)
        matrix = self.sprite_manager.obtener_nivel_ascii(self.current_image)
        builder = GameBuilder(matrix)
        builder.setup()
        self.game_state = builder.build()
    
    def buscar_solucion(self):
        print(self.game_state)
        h = heuristic
        self.solution = TreeSearch.A_asterisk(self.game_state,MainGoal(h),True)
        self.steps = self.solution.getTrace()
        
    
    def obtener_movimientos(self):
        inverse_directions = {
            (-1, 0): 'up',
            (1, 0): 'down',
            (0, -1): 'left',
            (0, 1): 'right'
        }

        self.moves =[]
        for i in range(len(self.steps) - 1):
            y,x = self.steps[i].state._player.position
            ny,nx = self.steps[i+1].state._player.position
        
            delta = (ny-y,nx-x)

            move = inverse_directions.get(delta)
            self.moves.append(move)
    
    def _presionar_teclas(self,tecla:list[str])->None:
        for key in tecla:
            pyautogui.keyDown(key)
            sleep(0.1)
            pyautogui.keyUp(key)

    def ejecutar_movimientos(self):
        self._presionar_teclas(self.moves)
    
    def wait(self):
        print(f"Esperando señal tecla s")
        while True:
            if keyboard.is_pressed('s'):
                break
            

    def stand_by(self):
        next_level = False
        print(f"Nivel {self.nivel} Completado\nPulsa escape para salir\nPulsa n para continuar jugando")
        while True:
            if keyboard.is_pressed('esc'):
                break
            if keyboard.is_pressed('n'):
                print("Jugando siguiente nivel")
                next_level = True
                break
            sleep(0.1)
        if next_level:
            self.moves = []
            self.steps = []
            self.jugar_nivel(self.nivel + 1,abrir_juego=False)