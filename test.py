from app.render.window import DiamondRushWindow
from time import sleep
from app.utils.constants import *
from app.utils.sprite_handler import SpriteManager
from app.logic.game_builder import GameBuilder
a = SpriteManager(SPRITES_PATH,SPECIAL_SPRITES_PATH)

a.cargar_sprites()
a = a.obtener_nivel_ascii(CURRENT_LEVEL_IMAGE_PATH)

builder = GameBuilder(a)
builder.setup()
print(builder.build())