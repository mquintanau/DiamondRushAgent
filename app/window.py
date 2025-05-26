import os
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import pyautogui

WIDTH, HEIGHT = pyautogui.size()
print(WIDTH,HEIGHT)

BAR_NAV = (16,149)
#BLOCK_SIZE = 58
#BAR_NAV = (20,155)
SCALE_BLOCK = 58/1080
BLOCK_SIZE=int(SCALE_BLOCK*HEIGHT)
GRID = (10,15)

class DiamondRushWindow:
    def __init__(self, total_levels=20, resolution=(BLOCK_SIZE*GRID[0], BLOCK_SIZE*GRID[1]), url=None):
        self.total_levels = total_levels
        self.resolution = (resolution[0]+BAR_NAV[0],resolution[1]+BAR_NAV[1])
        #print(self.resolution)
        self.url = url or "https://www.minijuegosgratis.com/v3/games/games/prod/219431/diamond-rush/index.html?"
        self.local_storage = {
            "isNewPlayer": "false",
            "mp-diamond-rush-first_run": "0",
        }
        for i in range(total_levels):
            self.local_storage[f"Level {i + 1}"] = "passed"
        self.driver = None
        self.screenshot_dir = "Levels"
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

        self._create_driver()
        driver = self.driver
        driver.get(self.url)

        # Inyectar localStorage
        for key, value in self.local_storage.items():
            driver.execute_script(f'window.localStorage.setItem("{key}", "{value}");')

        driver.execute_script(f'window.localStorage.setItem("levelToStart", "Level {nivel}");')
        driver.refresh()

        return driver
    
    def takeScreenshot(self,path:str):
        if self.driver:
            self.driver.save_screenshot(path)

    def screenshot_nivel(self,nivel):
        print(f"Capturando nivel {nivel}...")
        driver = self.abrir_juego(nivel)
        if driver is None:
            return False
        time.sleep(3)  # Esperar a que el juego cargue visualmente
        path = os.path.join(self.screenshot_dir, f"Level {nivel}.png")
        if not driver.save_screenshot(path):
            print(f"Error guardando captura del nivel {nivel}")
            driver.quit()
            return False
        print("Captura completada")
        driver.quit()
        return True

    def capturar_niveles(self):
        for nivel in range(1, self.total_levels + 1):
            self.screenshot_nivel(nivel)
        print(f"Capturas guardadas en: {self.screenshot_dir}")

    def jugar_nivel(self, nivel):
        self.driver = self.abrir_juego(nivel)
        if self.driver is None:
            return
        try:
            print(f"Juego iniciado en el nivel {nivel}. Pulsa Ctrl+C para salir.")
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.driver.get("youtube.com")
            print("Deteniendo")
            

    def detener(self):
        if self.driver:
            try:
                self.driver.quit()
                print("Navegador cerrado correctamente.")
            except Exception as e:
                print(f"Error al cerrar navegador: {e}")
            self.driver = None

# Ejecución directa
if __name__ == "__main__":
    bot = DiamondRushWindow()
    bot.jugar_nivel(8)
    #bot.capturar_niveles()