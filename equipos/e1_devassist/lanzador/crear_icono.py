"""Genera devassist.ico (burbuja de chat con </>) para el lanzador. Solo hace falta una vez."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TAM = 256
img = Image.new("RGBA", (TAM, TAM), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((12, 12, 244, 204), radius=48, fill=(15, 52, 96))
d.polygon([(60, 196), (60, 248), (116, 200)], fill=(15, 52, 96))
try:
    fuente = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 92)
except OSError:
    fuente = ImageFont.load_default()
d.text((128, 108), "</>", font=fuente, fill=(255, 196, 61), anchor="mm")
destino = Path(__file__).with_name("devassist.ico")
img.save(destino, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("Icono:", destino)
