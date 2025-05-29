import cv2
import os
from PIL import Image, ImageDraw
from shutil import copy2
import app.render.window as dw
import numpy as np
from skimage.metrics import structural_similarity as ssim
from app.utils.constants import *

def cargar_imagen(path,format = "RGB"): # L para escala de grises
    return Image.open(path).convert(format) 

def guardar_imagen(img: Image.Image,path):
    img.save(path)

def cortar_celdas(imagen_path, tam_celda=BLOCK_SIZE,color = "RGB") -> list[list[Image.Image]]:
    imagen = cv2.imread(imagen_path) #Para cortar imagen
    alto, ancho, _ = imagen.shape

    matriz = []
    for fila in range(1, alto - 1, tam_celda):
        fila_imagenes = []
        for col in range(0, ancho, tam_celda):
            # Extrae la celda
            celda = imagen[fila:fila + tam_celda, col:col + tam_celda]

            # Convierte de BGR a RGB
            celda_rgb = cv2.cvtColor(celda, cv2.COLOR_BGR2RGB)

            # Convierte a objeto PIL.Image
            img_pil = Image.fromarray(celda_rgb).convert(color)
            fila_imagenes.append(img_pil)
        matriz.append(fila_imagenes)
    return matriz

"""def guardar_todos_niveles():
    dw.DiamondRushWindow().capturar_niveles()"""

"""def guardar_todos_sprites():
    for level in range(1,TOTAL_LEVELS+1):
        image = f"Levels/Level {level}.png"
        grid = cortar_celdas(image,output_dir=f"All sprites/Level {level}")
    
    for row in grid:
        for image in row:
            guardar_imagen(image)
"""
def son_similares(img1, img2, threshold = IMAGE_THRESHOLD):
    arr1 = np.array(img1)
    arr2 = np.array(img2)
    score, _ = ssim(arr1, arr2, full=True)
    return score >= threshold

def crear_collage(image_paths, output_path):
        if not image_paths:
            return

        images = [Image.open(p).convert("RGBA") for p in image_paths]

        # Suponemos que todos los sprites tienen el mismo tamaño
        width, height = images[0].size
        cols = min(5, len(images))  # hasta 5 por fila
        rows = (len(images) + cols - 1) // cols

        collage = Image.new("RGBA", (cols * width, rows * height), (255, 255, 255, 0))
        #draw = ImageDraw.Draw(collage)

        for idx, img in enumerate(images):
            x = (idx % cols) * width
            y = (idx // cols) * height
            collage.paste(img, (x, y))

        collage.save(output_path)