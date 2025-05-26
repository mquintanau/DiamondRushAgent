import cv2
import os
from PIL import Image, ImageDraw
from shutil import copy2
import app.window as dw
import numpy as np
from skimage.metrics import structural_similarity as ssim

BLOCK_SIZE = 58
LEVELS = 20

SPRITES_DIR = "All sprites"
UNIQUE_DIR = "Sprites/img"
THRESHOLD = 0.68  # Similitud 0.85 ,0.8, 0.75 , 0.7 works

def load_image(path,format = "RGB"):
    return Image.open(path).convert(format) # Blanco y negro

def save_image(img: Image.Image,path):
    img.save(path)

def cortar_celdas(imagen_path, tam_celda=BLOCK_SIZE,color = "RGB") -> list[list[Image.Image]]:
    imagen = cv2.imread(imagen_path)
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

def getAllLevelsImage():
    dw.DiamondRushWindow().capturar_niveles()

def getAllSprites():
    for level in range(1,LEVELS+1):
        image = f"Levels/Level {level}.png"
        cortar_celdas(image,output_dir=f"All sprites/Level {level}")

def are_similar(img1, img2):
    arr1 = np.array(img1)
    arr2 = np.array(img2)
    score, _ = ssim(arr1, arr2, full=True)
    return score >= THRESHOLD

def spriteFind(img,spritesList):
    for i, sprite in enumerate(spritesList):
        if are_similar(img,sprite):
            return i
    return -1

def create_collage(image_paths, output_path):
        if not image_paths:
            return

        images = [Image.open(p).convert("RGBA") for p in image_paths]

        # Suponemos que todos los sprites tienen el mismo tamaño
        width, height = images[0].size
        cols = min(5, len(images))  # hasta 5 por fila
        rows = (len(images) + cols - 1) // cols

        collage = Image.new("RGBA", (cols * width, rows * height), (255, 255, 255, 0))
        draw = ImageDraw.Draw(collage)

        for idx, img in enumerate(images):
            x = (idx % cols) * width
            y = (idx // cols) * height
            collage.paste(img, (x, y))

        collage.save(output_path)


def filterSprites():
    
    os.makedirs(UNIQUE_DIR, exist_ok=True)

    # Guardar (indice, lista de rutas con colisiones)
    unique_sprites = []

    def find_collision_group(img_pil):
        for i, (ref_img, _) in enumerate(unique_sprites):
            if are_similar(img_pil, ref_img):
                return i
        return None
    # Recorremos los niveles
    for level_name in sorted(os.listdir(SPRITES_DIR)):
        level_path = os.path.join(SPRITES_DIR, level_name)
        if not os.path.isdir(level_path):
            continue

        for sprite_name in os.listdir(level_path):
            sprite_path = os.path.join(level_path, sprite_name)
            try:
                sprite_img = load_image(sprite_path,"L")
                collision_index = find_collision_group(sprite_img)
                if collision_index is not None:
                    # Agregar esta ruta a un grupo existente
                    unique_sprites[collision_index][1].append(sprite_path)
                else:
                    # Es único, guardar como nuevo grupo
                    unique_sprites.append((sprite_img, [sprite_path]))
            except Exception as e:
                print(f"Error al procesar {sprite_path}: {e}")

    # Guardamos los únicos y sus colisiones
    for i, (_, paths) in enumerate(unique_sprites):
        if not paths:
            continue
        
        first_path = paths[0]
        filename = os.path.basename(first_path)
        new_name = f"{i:03d}_{filename}"
        new_name = f"{i:03d}.png"
        dest_path = os.path.join(UNIQUE_DIR, new_name)
        os.makedirs(UNIQUE_DIR + "/Collisions", exist_ok=True)
        collage_dest = os.path.join(UNIQUE_DIR,"Collisions", new_name + "_collisions.png")

        try:
            copy2(first_path, dest_path)
            # # Guardar las rutas de colisiones
            # txt_path = os.path.splitext(dest_path)[0] + ".txt"
            # with open(txt_path, "w", encoding="utf-8") as f:
            #     for p in paths:
            #         f.write(p + "\n")
            #Collage
            create_collage(paths, collage_dest)

        except Exception as e:
            print(f"Error guardando sprite o colisiones: {e}")

    print(f" Procesados {sum(len(paths) for _, paths in unique_sprites)} sprites")
    print(f"{len(unique_sprites)} sprites únicos guardados en '{UNIQUE_DIR}'")

if __name__ == "__main__":
    #getAllLevelsImage()
    #getAllSprites()
    filterSprites()