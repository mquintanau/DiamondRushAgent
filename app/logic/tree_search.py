from __future__ import annotations
import heapq
from typing import Callable, Optional
from app.logic.game import GameState
from app.logic.main_goal import MainGoal
class TreeNode:
    def __init__(self, state: GameState, parent: Optional[TreeNode] = None) -> None:
        self.state = state
        self.parent = parent

    def depth(self) -> int:
        depth = 0
        current = self
        while current.parent:
            depth += 1
            current = current.parent
        return depth

    def getTrace(self) -> list[TreeNode]:
        steps = []
        current = self
        while current:
            steps.append(current)
            current = current.parent
        return steps[::-1]

    def __str__(self) -> str:
        return 

class TreeSearch:

    @staticmethod
    def A_asterisk(startState: GameState, goal: MainGoal, debug: bool = False) -> Optional[TreeNode]:
        if debug: print("Searching goal...")
        heap = []
        heapq.heappush(heap, (0, 0, TreeNode(startState)))
        count = 1

        while heap:
            current:TreeNode = heapq.heappop(heap)[2]

            if goal.completada(current.state):
                if debug:
                    print(f"A* Goal achieved at depth {current.depth()} after checking {count} nodes")
                return current

            for nextState in current.state.generar_posibles_estados():
              #if current.parent and nextState == current.parent.state:
                # continue #ESTO ES PARA NO VOLVER ATRAS PERO TOCA EN ALGUNO CASOS
              f = current.depth()  + goal.heuristic(nextState)
              heapq.heappush(heap, (f, count, TreeNode(nextState, current)))
              count += 1

        if debug:
            print("A*: Goal not found.")
        return None