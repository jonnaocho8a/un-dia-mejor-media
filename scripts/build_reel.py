from datetime import datetime, timezone, timedelta
from pathlib import Path
import subprocess, textwrap, json
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
VIDEO_DIR = SITE / "videos"
SITE.mkdir(exist_ok=True)
VIDEO_DIR.mkdir(parents=True, exist_ok=True)

# Contenido editorial original de la página; sin material de terceros.
IDEAS = [
    ("UN DÍA A LA VEZ", "No necesitas resolver toda tu vida hoy. Elige una tarea pequeña, hazla bien y permite que ese avance te recuerde que sí puedes seguir.", "¿Qué pequeño paso vas a dar hoy?"),
    ("TU ESFUERZO CUENTA", "Hay días en los que avanzar no se nota. Pero cada intento, cada aprendizaje y cada decisión responsable construyen algo que mañana puede darte nuevas oportunidades.", "Guarda este mensaje para recordarlo."),
    ("VUELVE A INTENTARLO", "Un tropiezo no borra lo que has aprendido. Descansa, revisa lo que puedes mejorar y vuelve a intentarlo con una idea más clara.", "Comparte este mensaje con alguien que lo necesite."),
    ("NO TE COMPARES", "Cada persona lleva un ritmo distinto. En lugar de medir tu camino con el de alguien más, mira cuánto has aprendido y qué puedes hacer mejor desde hoy.", "¿Qué has aprendido últimamente?"),
    ("EMPIEZA CON LO QUE TIENES", "No siempre llegan las condiciones perfectas. A veces el cambio empieza con los recursos que ya tienes, una decisión concreta y constancia para dar el siguiente paso.", "Escribe tu próximo paso.")
]

now = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=-6)))
title, body, cta = IDEAS[now.timetuple().tm_yday % len(IDEAS)]
date_key = now.strftime("%Y%m%d")
filename = f"un-dia-mejor-{date_key}.mp4"
out = VIDEO_DIR / filename
wav = SITE / "voice.wav"
text_file = SITE / "body.txt"

subprocess.run(["espeak-ng", "-v", "es", "-s", "145", "-w", str(wav), body], check=True)
text_file.write_text(body, encoding="utf-8")

# Gráfico vertical original, diseñado desde cero.
W, H = 1080, 1920
img = Image.new("RGB", (W, H), (13, 28, 44))
d = ImageDraw.Draw(img)
for y in range(H):
    t = y / H
    c = (int(13 + 9*t), int(28 + 17*t), int(44 + 21*t))
    d.line((0, y, W, y), fill=c)
d.ellipse((720, -180, 1300, 400), fill=(27, 68, 83))
d.ellipse((-250, 1450, 330, 2050), fill=(31, 61, 75))
font_bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 76)
font_body = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 52)
font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
d.rounded_rectangle((80, 180, 1000, 1740), radius=48, outline=(190, 166, 111), width=4)
d.text((125, 270), "UN DÍA MEJOR", font=font_small, fill=(224, 203, 157))
d.multiline_text((125, 500), textwrap.fill(title, 17), font=font_bold, fill=(255,255,255), spacing=25)
wrapped = textwrap.fill(body, 31)
d.multiline_text((125, 760), wrapped, font=font_body, fill=(232,237,240), spacing=22)
d.line((125, 1450, 955, 1450), fill=(190,166,111), width=3)
d.multiline_text((125, 1510), textwrap.fill(cta, 34), font=font_small, fill=(224,203,157), spacing=15)
still = SITE / "cover.png"
img.save(still)

# Video vertical 1080x1920 con narración generada, sin música ni recursos de terceros.
subprocess.run([
    "ffmpeg","-y","-loop","1","-i",str(still),"-i",str(wav),
    "-vf","scale=1080:1920,format=yuv420p",
    "-c:v","libx264","-preset","veryfast","-tune","stillimage",
    "-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",str(out)
], check=True, capture_output=True)

caption = f"{title.title()}\n\n{body}\n\n{cta}\n\n#UnDiaMejor #Motivacion #ElSalvador"
(SITE / "latest.json").write_text(json.dumps({
    "date": date_key, "title": title, "caption": caption,
    "video": f"videos/{filename}", "status": "GENERATED_NOT_SCHEDULED"
}, ensure_ascii=False, indent=2), encoding="utf-8")

html = f"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Un Día Mejor — Media</title>
<style>body{{font-family:Arial,sans-serif;background:#0d1c2c;color:#fff;margin:0;padding:24px}}main{{max-width:680px;margin:auto}}video{{width:100%;max-height:75vh;background:#000;border-radius:16px}}a{{color:#e0cb9d}}small{{color:#aab7c4}}</style>
<main><h1>Un Día Mejor</h1><p>Contenido original de Facebook</p><video controls playsinline src="videos/{filename}"></video><p>{title}</p><small>Generado {date_key}; publicación pendiente de programación en Metricool.</small></main></html>"""
(SITE / "index.html").write_text(html, encoding="utf-8")
print(f"VIDEO={out} TITLE={title}")
