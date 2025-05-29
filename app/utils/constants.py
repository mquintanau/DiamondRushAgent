import pyautogui,os

WIDTH, HEIGHT = pyautogui.size()
BAR_NAV = (16,149)
#BLOCK_SIZE = 58
#BAR_NAV = (20,155)
SCALE_BLOCK = 58/1080
BLOCK_SIZE= 58#int(SCALE_BLOCK*HEIGHT)
GRID = (10,15) #Juego esta en una cuadricula 10*15
TOTAL_LEVELS = 20
GAME_URL = "https://www.minijuegosgratis.com/v3/games/games/prod/219431/diamond-rush/index.html?"

GAME_SETTINGS = {
            "isNewPlayer": "false",
            "mp-diamond-rush-first_run": "0",
        }
for i in range(TOTAL_LEVELS):
            GAME_SETTINGS[f"Level {i + 1}"] = "passed"

LEVELS_SCREENSHOT_PATH = "assets/levels"
ALL_SPRITES_PATH = "assets/all sprites"
SPRITES_PATH = "assets/sprites/img"
SPECIAL_SPRITES_PATH = "assets/sprites/special"

IMAGE_THRESHOLD = 0.68  # Similitud 0.85 ,0.8, 0.75 , 0.7 works

TEMP_PATH = "assets/temp" #carpeta para jugar nivel actual
CURRENT_LEVEL_IMAGE_PATH = os.path.join(TEMP_PATH,"level.png")