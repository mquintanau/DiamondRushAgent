from __future__ import annotations
import heapq
from typing import Callable, Optional
from app.logic.game import GameState
from app.logic.main_goal import MainGoal
from collections import deque
import os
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

def obtener_vecinos_adyacentes(coords: list[tuple[int, int]]) -> list[tuple[int, int]]:
        vecinos = []
        for y, x in coords:
            vecinos.extend([
                (y - 1, x),  # arriba
                (y + 1, x),  # abajo
                (y, x - 1),  # izquierda
                (y, x + 1),  # derecha
            ])
        return vecinos


class TreeSearch:

    @staticmethod
    def A_asterisk(startState: GameState, goal: MainGoal, debug: bool = False) -> Optional[TreeNode]:
        if debug: print("Searching goal...")
        heap = []
        heapq.heappush(heap, (0, 0, TreeNode(startState)))
        count = 1
        max_depth_node = heap[0][2]

        visited = set()

        while heap:
            current:TreeNode = None
            costo, llegada , current = heapq.heappop(heap)
            
            if current.state in visited:
                continue
            visited.add(current.state)
            """print(current.depth())
            print(current.state)
            print("Cost:",costo)
            input()"""
            max_depth_node = current if current.depth() >= max_depth_node.depth() else max_depth_node
            #print(current.state._player.position)
            if goal.completada(current.state) :
                if debug:
                    print(f"A* Goal achieved at depth {current.depth()} after checking {count} nodes")
                return current
    
            for nextState in current.state.generar_posibles_estados():
    
                f =  goal.heuristic(nextState) 
                
                heapq.heappush(heap, (f, count, TreeNode(nextState, current)))
                count += 1
                if not count % 10000: print(count)

        if debug:
            print("A*: Goal not found. max depth:",max_depth_node.depth())
        return max_depth_node
    
    @staticmethod
    def path_distance(start_state: GameState, goal_coord: tuple[int, int]) -> Optional[int]:
        from app.logic.tree_search import TreeNode

        visited = set()
        queue = deque()
        root = TreeNode(start_state)
        queue.append(root)
        visited.add(start_state)

        while queue:
            current_node:TreeNode = queue.popleft()
            current_state = current_node.state

            if current_state._player.position == goal_coord:
                return current_node.depth()

            for next_state in current_state.generar_posibles_estados():
                if next_state not in visited:
                    visited.add(next_state)
                    queue.append(TreeNode(next_state, current_node))

        return None

    @staticmethod
    def nearby_element_dist(start_state: GameState, goal_list: list[tuple[int,int]]) -> Optional[int]:
        from app.logic.tree_search import TreeNode

        visited = set()
        queue = deque()
        root = TreeNode(start_state)
        queue.append(root)
        visited.add(start_state)

        while queue:
            current_node:TreeNode = queue.popleft()
            current_state = current_node.state

            if current_state._player.position in obtener_vecinos_adyacentes(goal_list):
                return current_node.depth() + 1

            for next_state in current_state.generar_posibles_estados():
                if next_state not in visited:
                    visited.add(next_state)
                    queue.append(TreeNode(next_state, current_node))

        return 10_000 #inf