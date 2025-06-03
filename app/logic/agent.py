from app.render.window import DiamondRushWindow
from app.utils.constants import CURRENT_LEVEL_IMAGE_PATH, SPRITES_PATH, SPECIAL_SPRITES_PATH
from app.utils.sprite_handler import SpriteManager
from app.logic.game_builder import GameBuilder
from app.logic.game import GameState
from app.logic.tree_search import TreeSearch,TreeNode
from app.logic.main_goal import MainGoal
from time import sleep
from app.logic.heuristics import heuristic,nearest_element_distance
from app.logic.info_goal import PressButtonGoal
from app.utils.world_repr import charTable
import pyautogui,keyboard
class Agent:

    def __init__(self):

        self.window = DiamondRushWindow()
        self.sprite_manager = SpriteManager(SPRITES_PATH,SPECIAL_SPRITES_PATH)
        self.sprite_manager.cargar_sprites()
        self.current_image = CURRENT_LEVEL_IMAGE_PATH
        self.game_state : GameState = None
        self.nivel = 0
        self.butones_rejas = {}

    def jugar_nivel(self, nivel: int,wait = False, abrir_juego = True):
        try:    
            if abrir_juego: self.abrir_juego(nivel)
            self.nivel = nivel
            self.should_wait = wait
            if wait: self.wait()

            self.set_game_state()
            if len(self.game_state._buttons) > 1:
                #No se que boton abre que
                #call a func that return the info in a dict
                #Jugamos para sacar info jaja
                self.buscar_info_botones()
                print(self.butones_rejas)
                self.window.driver.refresh()
                sleep(1)
                self.set_game_state()
                if wait: self.wait()
            
            rama = self.buscar_solucion()
            moves = self.obtener_movimientos(rama)
            self._presionar_teclas(moves)
            self.stand_by()
        except KeyboardInterrupt:
            return
    
    def abrir_juego(self,nivel:int):
        self.window.abrir_juego(nivel)
        sleep(3) # Para que cargue correctamente el nivel
    
    def set_game_state(self):
        self.window.take_screenshot(self.current_image)
        matrix = self.sprite_manager.obtener_nivel_ascii(self.current_image)
        builder = GameBuilder(matrix,self.butones_rejas)
        builder.setup()
        self.game_state = builder.build()


    def buscar_solucion(self) ->list[TreeNode]:
        print(self.game_state)
        h = heuristic
        self.solution = TreeSearch.A_asterisk(self.game_state,MainGoal(h),True)
        return self.solution.getTrace()
        
    
    def obtener_movimientos(self,list_states: list[TreeNode]) -> list[str]:
        inverse_directions = {
            (-1, 0): 'up',
            (0, 1): 'right',
            (1, 0): 'down',
            (0, -1): 'left'
        }

        moves =[]
        for i in range(len(list_states) - 1):
            y,x = list_states[i].state._player.position
            ny,nx = list_states[i+1].state._player.position
        
            delta = (ny-y,nx-x)

            move = inverse_directions.get(delta)
            moves.append(move)
        return moves
    
    def _presionar_teclas(self,tecla:list[str])->None:
        for key in tecla:
            pyautogui.keyDown(key)
            sleep(0.1)
            pyautogui.keyUp(key)
    
    def wait(self):
        print(f"Esperando señal tecla s")
        while True:
            if keyboard.is_pressed('s'):
                break
            
    def stand_by(self):
        next_level = False
        print(f"Nivel {self.nivel} Completado\nPulsa escape para salir\nPulsa n para continuar jugando")
        while True:
            if keyboard.is_pressed('esc') :
                break
            if keyboard.is_pressed('n') or not self.should_wait:
                print("Jugando siguiente nivel")
                next_level = True
                break
            sleep(0.1)
        if next_level:
            self.butones_rejas = {}
            self.nivel += 1
            self.jugar_nivel(self.nivel + 1,abrir_juego=False,wait=self.should_wait)

    def buscar_info_botones(self):

        def distancia(button):
            return nearest_element_distance(self.game_state._player.position,[button],self.game_state,self.game_state.walls)
        
        botones = self.game_state._buttons.copy()
        botones.sort(key=distancia)

        rejas = self.game_state._bars.copy()
        
        for boton in botones[:-1]:
            print(f"Buscando ruta hacia boton {boton}...")
            rama = TreeSearch.A_asterisk(self.game_state,PressButtonGoal(boton),debug=True).getTrace()
            print(len(rama))
            moves = self.obtener_movimientos(rama)
            self._presionar_teclas(moves)
            sleep(0.5)
            self.window.take_screenshot(CURRENT_LEVEL_IMAGE_PATH)
            mapa = self.sprite_manager.obtener_nivel_ascii(CURRENT_LEVEL_IMAGE_PATH)
            """for row in mapa:
                print(row)"""
            for y, x in rejas:
                if mapa[y][x] != charTable["bars"]:
                    self.butones_rejas[boton] = (y,x)
                    rejas.remove((y,x))
            self.window.driver.refresh()
            self.set_game_state()
            #self.wait()
        self.butones_rejas[botones[-1]] = rejas[0]