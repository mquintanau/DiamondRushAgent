from __future__ import annotations
import heapq
from typing import Optional
from app.logic.game.game import GameState
from app.logic.goals.main_goal import MainGoal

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
        if debug: print("Buscando objetivo...")
        heap = []
        heapq.heappush(heap, (0, 0, TreeNode(startState)))
        count = 1
        max_depth_node = heap[0][2]

        visited = set()
        try:
            while heap:
                current:TreeNode = None
                costo, llegada , current = heapq.heappop(heap)
                
                if current.state in visited:
                    continue
                visited.add(current.state)
                max_depth_node = current if current.depth() >= max_depth_node.depth() else max_depth_node
    
                if goal.completada(current.state) :
                    if debug:
                        print(f"A* Objetivo alcanzado en profundidad (movimientos) {current.depth()}")
                    return current
        
                for nextState in current.state.generar_posibles_estados():
        
                    f =  goal.heuristic(nextState) #+ current.depth() Greedy
                    
                    heapq.heappush(heap, (f, count, TreeNode(nextState, current)))
                    count += 1
                  
        except KeyboardInterrupt:
            if debug:
                print("A*: Goal not found. max depth:",max_depth_node.depth())
            return max_depth_node