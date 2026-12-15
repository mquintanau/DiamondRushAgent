from app.utils.image_handler import cargar_imagen, son_similares, cortar_celdas
from app.utils.constants import *
from app.utils.world_repr import *
import os
import logging

class SpriteManager:
    def __init__(self, sprites_path, special_sprites_path):
        self.sprites_path = sprites_path
        self.special_sprites_path = special_sprites_path
        self.sprites = []
        self.special_sprites = []

    def cargar_sprites(self):
        self.special_sprites = self._cargar_lista_sprites(self.special_sprites_path, "especiales")
        self.sprites = self._cargar_lista_sprites(self.sprites_path, "normales")

    def _cargar_lista_sprites(self, ruta, tipo):
        lista = []
        for archivo in sorted(os.listdir(ruta)):  # el indice del sprite depende del orden
            ruta_completa = os.path.join(ruta, archivo)
            if os.path.isfile(ruta_completa):
                try:
                    imagen = cargar_imagen(ruta_completa, "L")
                    lista.append(imagen)
                except Exception as e:
                    print(f"No se pudo cargar sprite {archivo} ({tipo}): {e}")
        return lista
    
    def buscar_sprite_en_lista(self,img, spritesList,thres=IMAGE_THRESHOLD):
        for i, sprite in enumerate(spritesList):
            if son_similares(img,sprite,threshold=thres):
                return i
        return None

    def obtener_nivel_ascii(self, imagen_matriz) -> list[list[str]]:
        matriz = cortar_celdas(imagen_matriz, color="L")

        if len(matriz) != GRID[1] or len(matriz[0]) != GRID[0]:
            raise ValueError("Dimensiones de la imagen no coinciden con la cuadricula esperada")

        tablero = []
        for fila in matriz:
            fila_convertida = []
            for imagen in fila:
                num_sprite = self.buscar_sprite_en_lista(imagen, self.special_sprites, 0.98)
                if num_sprite is not None:
                    num_sprite += len(self.sprites)  # offset para los especiales
                else:
                    num_sprite = self.buscar_sprite_en_lista(imagen, self.sprites)

                tipo = spriteTable.get(str(num_sprite))
                simbolo = charTable.get(tipo, charTable["wall"])
                fila_convertida.append(simbolo)

            tablero.append(fila_convertida)

        return tablero