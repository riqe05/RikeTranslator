"""Junta as imagens do teste numa só e escreve no registro, em base64."""
import base64, io, pathlib
from PIL import Image

files = sorted(pathlib.Path(__file__).resolve().parent.parent.joinpath("shots").glob("*.png"),
               key=lambda p: int(p.name.split("-")[0]))
images = [Image.open(f).convert("RGB") for f in files]
w, h = images[0].size
sheet = Image.new("RGB", (w * 4, h * ((len(images) + 3) // 4)), "white")
for i, image in enumerate(images):
    sheet.paste(image, ((i % 4) * w, (i // 4) * h))
sheet.thumbnail((2200, 2200))
out = io.BytesIO()
sheet.save(out, "JPEG", quality=72)
text = base64.b64encode(out.getvalue()).decode()
for i in range(0, len(text), 4000):
    print("IMG:" + text[i:i + 4000])
# uma das telas em tamanho real, para conferir a letra
out = io.BytesIO(); next(i for f, i in zip(files, images) if f.name == "1-historico.png").crop((280, h - 200, 960, h - 40)).save(out, "JPEG", quality=85)
text = base64.b64encode(out.getvalue()).decode()
for i in range(0, len(text), 4000):
    print("GRANDE:" + text[i:i + 4000])
