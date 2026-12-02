from datetime import datetime, timezone, timedelta
from pathlib import Path
import subprocess, textwrap, json, re

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
VIDEO_DIR = SITE / "videos"
FRAMES = SITE / "frames"
for folder in (SITE, VIDEO_DIR, FRAMES):
    folder.mkdir(parents=True, exist_ok=True)

# Banco editorial propio. Mensajes prácticos y originales, sin reutilizar contenido ajeno. Build diario verificable.
IDEAS = [
    ("UN DÍA A LA VEZ", "No necesitas resolver toda tu vida hoy. A veces basta con ordenar una pendiente, hacer esa llamada que has postergado o terminar una tarea pequeña. Cuando concentras tu energía en el paso que sí puedes dar, recuperas claridad y avanzas sin exigirte tener todas las respuestas.", "¿Qué pequeño paso vas a dar hoy?"),
    ("TU ESFUERZO CUENTA", "Hay días en los que parece que nada cambia, pero aprender algo nuevo, cumplir una responsabilidad o volver a intentarlo también es avanzar. No midas tu progreso solamente por los resultados visibles. Reconoce el trabajo que estás haciendo y sigue construyendo con paciencia.", "Guarda este mensaje para recordarlo."),
    ("VUELVE A INTENTARLO", "Un tropiezo no borra lo que has aprendido ni define todo lo que puedes lograr. Date un momento para respirar, identifica qué puedes mejorar y cambia lo que no funcionó. No se trata de repetir lo mismo, sino de volver con más experiencia y una idea más clara.", "Compártelo con alguien que lo necesite."),
    ("NO TE COMPARES", "Cada persona lleva una historia y un ritmo diferente. Comparar tu proceso con el resultado de alguien más puede hacerte olvidar lo que ya has superado. Mira tus propios avances, aprende de tus errores y elige una acción concreta que te acerque a tus metas.", "¿Qué has aprendido últimamente?"),
    ("EMPIEZA CON LO QUE TIENES", "No siempre llegan las condiciones perfectas para comenzar. Revisa qué recursos, conocimientos y oportunidades tienes hoy, aunque parezcan pequeños. Da un primer paso realista, aprende durante el camino y ajusta tu estrategia. La constancia puede convertir una acción sencilla en un cambio importante.", "Escribe tu próximo paso.")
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

# Duración real de la narración para sincronizar escenas y subtítulos.
probe = subprocess.run(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(wav)],
    check=True, capture_output=True, text=True
)
duration = float(probe.stdout.strip())

sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if s.strip()]
weights = [max(1, len(s.split())) for s in sentences]
total_weight = sum(weights)
durations = [duration * w / total_weight for w in weights]

W, H = 1080, 1920
font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
bold_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
font_brand = ImageFont.truetype(bold_path, 34)
font_title = ImageFont.truetype(bold_path, 76)
font_sub = ImageFont.truetype(bold_path, 49)
font_cta = ImageFont.truetype(bold_path, 38)

def wrap_words(draw, text, font, max_width):
    words = text.split()
    lines, line = [], ""
    for word in words:
        candidate = (line + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            line = candidate
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines

def draw_centered(draw, lines, font, y, fill, spacing=20):
    heights = [draw.textbbox((0,0), line, font=font)[3] for line in lines]
    total = sum(heights) + spacing * (len(lines)-1)
    yy = y - total // 2
    for line, h in zip(lines, heights):
        box = draw.textbbox((0,0), line, font=font)
        x = (W - (box[2]-box[0])) // 2
        draw.text((x, yy), line, font=font, fill=fill)
        yy += h + spacing

def make_frame(index, subtitle, progress):
    img = Image.new("RGB", (W,H), (12, 27, 43))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        color = (int(12+7*t), int(27+18*t), int(43+20*t))
        d.line((0,y,W,y), fill=color)
    d.ellipse((720,-180,1300,400), fill=(27,67,82))
    d.ellipse((-250,1500,330,2050), fill=(29,58,72))
    d.rounded_rectangle((65,120,1015,1800), radius=46, outline=(190,166,111), width=3)
    d.text((120,190), "UN DÍA MEJOR", font=font_brand, fill=(224,203,157))
    title_lines = wrap_words(d, title, font_title, 820)
    draw_centered(d, title_lines, font_title, 530, (255,255,255), 18)
    d.rounded_rectangle((125,880,955,1370), radius=34, fill=(21,43,60), outline=(77,105,119), width=2)
    sub_lines = wrap_words(d, subtitle, font_sub, 700)
    draw_centered(d, sub_lines, font_sub, 1120, (242,245,247), 20)
    d.line((125,1570,955,1570), fill=(190,166,111), width=3)
    d.text((125,1620), "UN MENSAJE PARA SEGUIR ADELANTE", font=font_brand, fill=(224,203,157))
    d.rounded_rectangle((125,1720,955,1734), radius=7, fill=(70,88,101))
    d.rounded_rectangle((125,1720,125+int(830*progress),1734), radius=7, fill=(224,203,157))
    path = FRAMES / f"scene-{index:02d}.png"
    img.save(path)
    return path

frames = []
elapsed = 0.0
srt = []
for i, (sentence, seconds) in enumerate(zip(sentences, durations), start=1):
    start = elapsed
    elapsed += seconds
    frame = make_frame(i, sentence, min(1.0, elapsed/duration))
    frames.append((frame, seconds))
    def stamp(sec):
        ms = int(round(sec*1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    srt.append(f"{i}\n{stamp(start)} --> {stamp(elapsed)}\n{sentence}\n")

concat = SITE / "scenes.txt"
with concat.open("w", encoding="utf-8") as f:
    for frame, seconds in frames:
        f.write(f"file '{frame.as_posix()}'\n")
        f.write(f"duration {seconds:.3f}\n")
    f.write(f"file '{frames[-1][0].as_posix()}'\n")
(SITE / "subtitles.srt").write_text("\n".join(srt), encoding="utf-8")

subprocess.run([
    "ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-i",str(wav),
    "-vf","fps=30,scale=1080:1920,format=yuv420p",
    "-c:v","libx264","-preset","veryfast","-crf","21",
    "-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",str(out)
], check=True, capture_output=True)

caption = f"{title.title()}\n\n{body}\n\n{cta}\n\n#UnDiaMejor #Motivacion #ElSalvador"
(SITE / "latest.json").write_text(json.dumps({
    "date": date_key, "title": title, "caption": caption,
    "video": f"videos/{filename}", "status": "GENERATED_NOT_SCHEDULED",
    "duration_seconds": round(duration, 1), "format": "1080x1920",
    "subtitles": "subtitles.srt"
}, ensure_ascii=False, indent=2), encoding="utf-8")

html = f"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Un Día Mejor — Media</title>
<style>body{{font-family:Arial,sans-serif;background:#0d1c2c;color:#fff;margin:0;padding:24px}}main{{max-width:680px;margin:auto}}video{{width:100%;max-height:75vh;background:#000;border-radius:16px}}a{{color:#e0cb9d}}small{{color:#aab7c4}}</style>
<main><h1>Un Día Mejor</h1><p>Contenido original para Facebook</p><video controls playsinline src="videos/{filename}"></video><h2>{title}</h2><p>{body}</p><small>Generado {date_key}. Publicación pendiente de programación en Metricool.</small></main></html>"""
(SITE / "index.html").write_text(html, encoding="utf-8")
print(f"VIDEO={out} TITLE={title} DURATION={duration:.1f}s SCENES={len(frames)}")
