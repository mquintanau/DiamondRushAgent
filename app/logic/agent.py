from app.render.window import DiamondRushWindow
from app.utils.constants import CURRENT_LEVEL_IMAGE_PATH, SPRITES_PATH, SPECIAL_SPRITES_PATH, TOTAL_LEVELS
from app.utils.sprite_handler import SpriteManager
from app.logic.game.game_builder import GameBuilder
from app.logic.game.game import GameState
from app.logic.graph_search import TreeSearch,TreeNode
from app.logic.goals.main_goal import MainGoal,nearest_element_distance
from time import sleep
from app.logic.goals.info_goal import PressButtonGoal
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
            print("\033c", end="")  # limpia pantalla

            if wait: self.wait()

            self.set_game_state()
            if len(self.game_state._buttons) > 1:
                #No se que boton abre que
                self.buscar_info_botones()
                sleep(1)
                self.set_game_state()
            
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
        self.solution = TreeSearch.A_asterisk(self.game_state,MainGoal(),True)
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

            #print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
            #print(list_states[i].state)
            #print(delta)

            move = inverse_directions.get(delta)
            #print(move)
            moves.append(move)
        return moves
    
    def _presionar_teclas(self,tecla:list[str])->None:
        for key in tecla:
            pyautogui.keyDown(key)
            sleep(0.1)
            pyautogui.keyUp(key)
    
    def wait(self,string=None):
        if string:
            print(string)
        else:
            print(f"Esperando señal de tecla 'n'")
        while True:
            if keyboard.is_pressed('n'):
                break

    def buscar_info_botones(self):

        def distancia(button):
            return nearest_element_distance(self.game_state._player.position,[button],self.game_state,self.game_state.walls)
        
        botones = self.game_state._buttons.copy()
        botones.sort(key=distancia)

        rejas = self.game_state._bars.copy()
        
        for boton in botones[:-1]:
            print(f"Buscando ruta hacia boton {boton}...")
            rama = TreeSearch.A_asterisk(self.game_state,PressButtonGoal(boton)).getTrace()
            moves = self.obtener_movimientos(rama)
            self._presionar_teclas(moves)
            sleep(0.5)
            self.window.take_screenshot(CURRENT_LEVEL_IMAGE_PATH)
            mapa = self.sprite_manager.obtener_nivel_ascii(CURRENT_LEVEL_IMAGE_PATH)
            for y, x in rejas:
                if mapa[y][x] != charTable["bars"]:
                    self.butones_rejas[boton] = (y,x)
                    rejas.remove((y,x))
            self.window.driver.refresh()
            self.set_game_state()
        self.butones_rejas[botones[-1]] = rejas[0]

    def stand_by(self):
        next_level = False
        print(f"Nivel {self.nivel} Completado\n")
        if self.should_wait: print("Pulsa escape para salir\nPulsa n para continuar jugando")
        if self.nivel + 1 > TOTAL_LEVELS: return
        else:
            print("Continuando siguiente nivel...")
            sleep(3)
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
            self.jugar_nivel(self.nivel + 1,abrir_juego=False,wait=self.should_wait)