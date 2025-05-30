from app.render.window import DiamondRushWindow
from time import sleep
from app.utils.constants import *
from app.utils.sprite_handler import SpriteManager
from app.logic.game_builder import GameBuilder
from app.logic.tree_search import TreeSearch
a = SpriteManager(SPRITES_PATH,SPECIAL_SPRITES_PATH)

a.cargar_sprites()
a = a.obtener_nivel_ascii(CURRENT_LEVEL_IMAGE_PATH)

builder = GameBuilder(a)
builder.setup()
state = builder.build()
print(state)

print(TreeSearch.nearby_element_dist(state,state._doors))