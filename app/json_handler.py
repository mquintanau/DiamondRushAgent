import json

SPRITE_ID_PATH = "SpriteId.json"
SPRITE_ID_NO_WALLS_PATH = "Sprites/SpriteId-noWalls.json"
CHAR_TABLE_PATH = "Sprites/CharTable.json"

def removeWallsMap(path=SPRITE_ID_PATH):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    mapping = {}
    for key, value in data.items():
        if "wall" in value:
            continue
        else:
            mapping[int(key)] = value
    return mapping

def generateCharTable(path=SPRITE_ID_NO_WALLS_PATH):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    mapping = {}
    for _, value in data.items(): 
        mapping[value] = value[0]

    return mapping

def saveJson(obj,fileName):
    with open(fileName, 'w') as f:
        json.dump(obj, f,indent=4)

saveJson(removeWallsMap(),SPRITE_ID_NO_WALLS_PATH)
saveJson(generateCharTable(),CHAR_TABLE_PATH)