
SWITCH_SIZE = 4

import random

class Puzzle:

    def __init__(self,n: int, starter: tuple[int,...]):
        self.size = n
        self.initial_state: tuple[int,...] = starter
        self.log: dict[int,str] = {}
        self.goal: tuple[int,...] = tuple(range(1,n+1))  # fully sorted array
        self.scramble_moves: list[str] = []

    def rotate_left(self, currBoard: tuple[int,...]):
        return currBoard[1:] + (currBoard[0],)
    
    def rotate_right(self, currBoard: tuple[int,...]):
        return (currBoard[-1],) + currBoard[:-1]
    
    def switch(self, currBoard:tuple[int,...]):
        return currBoard[:SWITCH_SIZE][::-1]+currBoard[SWITCH_SIZE:]
    
    def addToLog(self, action: str):
        if action in ("LeftR", "RightR", "Switch"):
            self.log[len(self.log)] = action
            
    def checkEnd(self, currBoard:tuple[int,...]):
        return currBoard == self.goal or currBoard == self.goal[::-1]
    
    def genRandom(self, scramble_steps: int = 36):
        """Generate a randomized but solver-friendly instance by scrambling the goal."""
        state = self.goal
        self.scramble_moves = []

        actions = ("rotate_left", "rotate_right", "switch")
        inverse = {
            "rotate_left": "rotate_right",
            "rotate_right": "rotate_left",
            "switch": "switch",
        }
        last_action = None

        for _ in range(max(1, scramble_steps)):
            candidates = []
            for action in actions:
                if last_action is not None and inverse[last_action] == action:
                    continue
                candidates.append(action)

            action = random.choice(candidates)
            if action == "rotate_left":
                state = self.rotate_left(state)
            elif action == "rotate_right":
                state = self.rotate_right(state)
            else:
                state = self.switch(state)

            self.scramble_moves.append(action)
            last_action = action

        self.initial_state = state
        return

