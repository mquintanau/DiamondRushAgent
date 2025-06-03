from app.logic.game import GameState
from app.render.window import DiamondRushWindow
from app.logic.tree_search import TreeSearch,TreeNode
from app.logic.info_goal import InfoGoal
def hInfo():
    pass



def buscar_info_botones(state:GameState,window:DiamondRushWindow) -> dict:
    d = {}
    goal = TreeSearch.A_asterisk(state,InfoGoal(hInfo))

    inverse_directions = {
            (-1, 0): 'up',
            (0, 1): 'right',
            (1, 0): 'down',
            (0, -1): 'left'
        }

    self.moves =[]
    for i in range(len(self.steps) - 1):
        y,x = self.steps[i].state._player.position
        ny,nx = self.steps[i+1].state._player.position
    
        delta = (ny-y,nx-x)

        move = inverse_directions.get(delta)
        self.moves.append(move)
    return d