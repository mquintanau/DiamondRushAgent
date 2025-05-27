from __future__ import annotations
import heapq
from typing import Callable, Optional
from app.board_class import DiamondRushBoard
class TreeNode:
    def __init__(self, state: DiamondRushBoard, parent: Optional[TreeNode] = None) -> None:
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
            steps.insert(0, current.state)
            current = current.parent
        return steps

    def __str__(self) -> str:
        return 

class TreeSearch:

    @staticmethod
    def aAsterisk(startNode: DiamondRushBoard, heuristic: Callable,goal:DiamondRushBoard, debug: bool = False) -> Optional[TreeNode]:
        heap = []
        heapq.heappush(heap, (0, 0, TreeNode(startNode)))
        count = 1

        while heap:
            current:TreeNode = heapq.heappop(heap)[2]
            if current.state == goal:
                if debug:
                    print(f"A* ({heuristic.__name__}): Goal achieved at depth {current.depth()} after checking {count} nodes")
                return current

            for nextState in current.state.generar_siguientes_estados():
              if current.parent and nextState == current.parent.state:
                 continue #ESTO ES PARA NO VOLVER ATRAS PERO TOCA EN ALGUNO CASOS
              f = current.depth()  + heuristic(nextState)
              heapq.heappush(heap, (f, count, TreeNode(nextState, current)))
              count += 1

        if debug:
            print("A*: Goal not found.")
        return None