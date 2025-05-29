import os
import logging
from typing import List, Tuple
from PIL import Image
from shutil import copy2

from utils.image_handler import cargar_imagen, crear_collage, son_similares

logger = logging.getLogger(__name__)

class SpriteFilter:
    def __init__(self, sprites_dir: str, unique_dir: str, threshold: float):
        self.sprites_dir = sprites_dir
        self.unique_dir = unique_dir
        self.threshold = threshold
        self.unique_sprites: List[Tuple[Image.Image, List[str]]] = []

    def _encontrar_grupo_colision(self, img: Image.Image) -> int | None:
        for i, (ref_img, _) in enumerate(self.unique_sprites):
            if son_similares(img, ref_img, threshold=self.threshold):
                return i
        return None

    def _procesar_sprite(self, sprite_path: str):
        try:
            img = cargar_imagen(sprite_path, "L")
            idx = self._encontrar_grupo_colision(img)
            if idx is not None:
                self.unique_sprites[idx][1].append(sprite_path)
            else:
                self.unique_sprites.append((img, [sprite_path]))
        except Exception as e:
            logger.warning(f"Error al procesar {sprite_path}: {e}")

    def _guardar_resultados(self):
        os.makedirs(self.unique_dir, exist_ok=True)
        collage_dir = os.path.join(self.unique_dir, "Collisions")
        os.makedirs(collage_dir, exist_ok=True)

        for i, (_, paths) in enumerate(self.unique_sprites):
            if not paths:
                continue

            first_path = paths[0]
            new_name = f"{i:03d}.png"
            dest_path = os.path.join(self.unique_dir, new_name)
            collage_path = os.path.join(collage_dir, f"{new_name}_collisions.png")

            try:
                copy2(first_path, dest_path)
                crear_collage(paths, collage_path)
            except Exception as e:
                logger.warning(f"Error guardando sprite o collage: {e}")

        total = sum(len(paths) for _, paths in self.unique_sprites)
        logger.info(f"Procesados {total} sprites")
        logger.info(f"{len(self.unique_sprites)} sprites únicos guardados en '{self.unique_dir}'")

    def filtrar(self):
        for level_name in sorted(os.listdir(self.sprites_dir)):
            level_path = os.path.join(self.sprites_dir, level_name)
            if not os.path.isdir(level_path):
                continue

            for sprite_name in os.listdir(level_path):
                sprite_path = os.path.join(level_path, sprite_name)
                self._procesar_sprite(sprite_path)

        self._guardar_resultados()