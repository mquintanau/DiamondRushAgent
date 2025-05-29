import os
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from app.constants import *

# WIDTH, HEIGHT = pyautogui.size()
# print(WIDTH,HEIGHT)

# BAR_NAV = (16,149)
# #BLOCK_SIZE = 58
# #BAR_NAV = (20,155)
# SCALE_BLOCK = 58/1080
# BLOCK_SIZE=int(SCALE_BLOCK*HEIGHT)
# GRID = (10,15)

class DiamondRushWindow:
    def __init__(self, total_levels = TOTAL_LEVELS, resolution= None, url=None):
        self.total_levels = total_levels
        self.resolution = resolution or (BLOCK_SIZE*GRID[0]+BAR_NAV[0], BLOCK_SIZE*GRID[1]+BAR_NAV[1])
        self.url = url or GAME_URL
        self.local_storage = GAME_SETTINGS
        self.driver = None
        self.screenshot_dir = LEVELS_SCREENSHOT_PATH 
        os.makedirs(self.screenshot_dir, exist_ok=True)

    def _create_driver(self):
        options = Options()
        options.add_argument(f"--window-size={self.resolution[0]},{self.resolution[1]}")
        options.add_argument("--window-position=0,0")
        options.add_experimental_option("excludeSwitches", ["enable-logging"])
        self.driver = webdriver.Chrome(options=options)
        return self.driver

    def abrir_juego(self, nivel):
        if nivel < 1 or nivel > self.total_levels:
            print(f"Nivel inválido: {nivel}")
            return None

        print(f"Abriendo juego en nivel {nivel}...")
        self._create_driver()
        driver = self.driver
        driver.get(self.url)

        # Inyectar localStorage (Insertar configuraciom)
        for key, value in self.local_storage.items():
            driver.execute_script(f'window.localStorage.setItem("{key}", "{value}");')

        driver.execute_script(f'window.localStorage.setItem("levelToStart", "Level {nivel}");')

        # Refrescamos para aplicar configuración
        driver.refresh()
        print(f"Juego abierto en nivel {nivel}")
        return driver
    
    def take_screenshot(self, path:str):
        if self.driver:
            return self.driver.save_screenshot(path)

    def screenshot_nivel(self, nivel):
        print(f"Capturando nivel {nivel}...")

        driver = self.abrir_juego(nivel)
        if driver is None:
            return False
        
        time.sleep(3)  # Esperar a que el juego cargue visualmente
        path = os.path.join(self.screenshot_dir, f"Level {nivel}.png")
        if not self.take_screenshot(path):
            print(f"Error guardando captura del nivel {nivel}")
            driver.quit()
            return False
        print("Captura completada")
        driver.quit()
        return True

    def capturar_todos_niveles(self):
        for nivel in range(1, self.total_levels + 1):
            self.screenshot_nivel(nivel)
        print(f"Capturas guardadas en: {self.screenshot_dir}")

    def cerrar_ventana(self):
        if self.driver: 
            self.driver.maximize_window()
            self.driver.close()

    def presionar_teclas_moverse(self,tecla:str | list[str])->None:
        if type(tecla) == str:
            pyautogui.keyDown(tecla)
            time.sleep(0.1)
            pyautogui.keyUp(tecla)
            return
        
        for key in tecla:
            self.presionar_teclas_moverse(key)

# Ejecución directa
if __name__ == "__main__":
    bot = DiamondRushWindow()
    bot.abrir_juego(14)
    while True:
        pass
    #bot.capturar_niveles()