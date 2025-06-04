from app.logic.agent import Agent
from app.utils.constants import TOTAL_LEVELS
import sys

level = 1
_wait = True
if len(sys.argv) > 1:
    try:
        level = int(sys.argv[1])  
        assert (level <= TOTAL_LEVELS and level > 0)
    except ValueError:
        print("Por favor, ingresa un número de nivel válido.")
        exit()
    except AssertionError:
        print(f"Por favor, ingresa un número de nivel del 1 al {TOTAL_LEVELS}")
        exit()
if "-not-wait" in sys.argv:
    _wait = False
    
bot = Agent()
bot.jugar_nivel(level,wait=_wait)