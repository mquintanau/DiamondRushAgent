class Player:
    def __init__(self, position: tuple[int, int], has_key: bool = False):
        self.position = position
        self.has_key = has_key

    def copy(self):
        return Player(self.position,self.has_key)
    
    def __eq__(self, other):
        return isinstance(other, Player) and self.position == other.position and self.has_key == other.has_key

    def __hash__(self):
        return hash((self.position, self.has_key))

    def __repr__(self):
        return f"Player(pos={self.position}, key={self.has_key})"
