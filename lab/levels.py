"""Extraccion de niveles desde las capturas de pantalla (offline).

Reutiliza el pipeline de vision del repositorio original (SpriteManager + SSIM)
para convertir cada captura `assets/levels/Level N.png` en una matriz ASCII, y la
guarda en `data/levels.json` para que los experimentos no dependan del navegador.

Uso:
    python -m lab.levels            # regenera data/levels.json
"""
from __future__ import annotations

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS_JSON = os.path.join(ROOT, "data", "levels.json")

# Mapeos boton -> reja conocidos. Los de los niveles 9, 14 y 17 vienen de los
# comentarios en play_on_console.py (descubiertos por el agente original en el
# navegador). El resto se infiere con lab/button_mapping.py.
KNOWN_BUTTON_BARS: dict[int, dict[tuple[int, int], tuple[int, int]]] = {
    9: {(5, 1): (5, 4), (7, 8): (8, 2), (12, 5): (11, 7)},
    14: {(11, 4): (11, 6), (11, 1): (7, 3), (7, 8): (4, 2), (8, 4): (5, 7)},
    17: {(5, 4): (5, 2), (5, 7): (4, 8), (9, 8): (5, 5)},
}


def extract_all(total_levels: int = 20) -> dict[int, list[list[str]]]:
    cwd = os.getcwd()
    os.chdir(ROOT)  # las rutas de assets del repo original son relativas
    try:
        from app.utils.constants import SPRITES_PATH, SPECIAL_SPRITES_PATH
        from app.utils.sprite_handler import SpriteManager

        sm = SpriteManager(SPRITES_PATH, SPECIAL_SPRITES_PATH)
        sm.cargar_sprites()
        return {
            lvl: sm.obtener_nivel_ascii(f"assets/levels/Level {lvl}.png")
            for lvl in range(1, total_levels + 1)
        }
    finally:
        os.chdir(cwd)


def load_ascii_levels() -> dict[int, list[list[str]]]:
    if not os.path.exists(LEVELS_JSON):
        save(extract_all())
    with open(LEVELS_JSON, encoding="utf-8") as f:
        data = json.load(f)
    return {int(k): v for k, v in data["levels"].items()}


def load_button_maps() -> dict[int, dict[tuple[int, int], tuple[int, int]]]:
    """Mapeos boton->reja: conocidos + inferidos (si ya se corrio la inferencia)."""
    maps = {k: dict(v) for k, v in KNOWN_BUTTON_BARS.items()}
    if os.path.exists(LEVELS_JSON):
        with open(LEVELS_JSON, encoding="utf-8") as f:
            data = json.load(f)
        for lvl, pairs in data.get("inferred_button_bars", {}).items():
            maps.setdefault(int(lvl), {tuple(b): tuple(r) for b, r in pairs})
    return maps


def save(levels: dict[int, list[list[str]]], inferred: dict | None = None) -> None:
    os.makedirs(os.path.dirname(LEVELS_JSON), exist_ok=True)
    data = {"levels": {str(k): v for k, v in levels.items()}}
    if os.path.exists(LEVELS_JSON) and inferred is None:
        with open(LEVELS_JSON, encoding="utf-8") as f:
            inferred = json.load(f).get("inferred_button_bars")
    if inferred:
        data["inferred_button_bars"] = inferred
    with open(LEVELS_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    lv = extract_all()
    save(lv)
    print(f"{len(lv)} niveles guardados en {LEVELS_JSON}")
