# Ascci char to represent each tile of the board

#From 0 to 83, missing ones are walls 
#84+ casos esperciales, como roca sobre trampa
spriteTable: dict = {
    "17": "floor",
    "18": "diamond",
    "23": "goal",
    "32": "player",
    "37": "rock",
    "43": "trap",
    "44": "hole",
    "45": "door",
    "46": "key",
    "47": "button",
    "48": "bars",
    "54": "lava",
    "55": "lava",
    "61": "lava",
    "62": "lava",
    "78": "goal",
    "80": "diamond",
    "81": "floor",
    "82": "diamond",
    "83": "floor",
    "84": "player",
    ##Especial
    "85": "rock_trap",
    "86": "trap"
}

charTable: dict = {
    "floor": "f",
    "diamond": "d",
    "goal": "g",
    "player": "p",
    "rock": "r",
    "trap": "t",
    "hole": "h",
    "door": "D",
    "key": "k",
    "button": "b",
    "bars": "B",
    "lava": "l",
    "wall": "■",
    "rock_trap": "*"
}
