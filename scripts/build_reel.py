import json
import os
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
VIDEO_DIR = SITE / "videos"
INPUT_DIR = ROOT / "authorized_clips"
SOURCE = INPUT_DIR / "clip.mp4"
MANIFEST = INPUT_DIR / "clip.json"
TZ = ZoneInfo("America/El_Salvador")

def block(reason):
    print(f"BLOCKED: {reason}")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as f:
            f.write("ready=false\n")
    return

def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True)

# Fail closed: never fabricate a clip, narration, quote card, or placeholder Reel.
if not SOURCE.is_file():
    block("No existe authorized_clips/clip.mp4. Se requiere un video fuente autorizado.")
    raise SystemExit(0)
if not MANIFEST.is_file():
    block("Falta authorized_clips/clip.json con los datos de derechos y edición.")
    raise SystemExit(0)

try:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
except Exception as exc:
    block(f"clip.json no es JSON válido: {exc}")
    raise SystemExit(0)

required = ["rights_holder", "permission_reference", "source_url", "caption", "editorial_context"]
missing = [key for key in required if not str(data.get(key, "")).strip()]
if missing:
    block("Faltan campos obligatorios en clip.json: " + ", ".join(missing))
    raise SystemExit(0)
if data.get("commercial_use_authorized") is not True:
    block("No hay autorización comercial expresa registrada. No se procesa ni publica.")
    raise SystemExit(0)
if not str(data["source_url"]).startswith("https://"):
    block("source_url debe ser HTTPS.")
    raise SystemExit(0)

start = float(data.get("start_seconds", 0))
probe = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(SOURCE)])
source_duration = float(probe.stdout.strip())
end = float(data.get("end_seconds", source_duration))
if start < 0 or end <= start or end > source_duration + 0.05:
    block("El rango start_seconds/end_seconds no es válido para el video fuente.")
    raise SystemExit(0)
clip_duration = end - start
if clip_duration < 10 or clip_duration > 90:
    block(f"Duración no válida ({clip_duration:.1f}s). El clip debe durar entre 10 y 90 segundos.")
    raise SystemExit(0)

# Require original source audio; do not add synthetic narration or horror-like TTS.
audio = run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(SOURCE)])
if not audio.stdout.strip():
    block("El video fuente no contiene audio original. No se añade voz artificial.")
    raise SystemExit(0)

now = datetime.now(TZ)
date_key = now.strftime("%Y%m%d")
filename = f"un-dia-mejor-clipping-{date_key}.mp4"
SITE.mkdir(exist_ok=True)
VIDEO_DIR.mkdir(parents=True, exist_ok=True)
out = VIDEO_DIR / filename

# Vertical crop for Facebook Reel, preserving the source clip and its audio.
run([
    "ffmpeg", "-y", "-ss", str(start), "-i", str(SOURCE), "-t", str(clip_duration),
    "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,format=yuv420p",
    "-map", "0:v:0", "-map", "0:a:0", "-c:v", "libx264", "-preset", "veryfast",
    "-crf", "21", "-c:a", "aac", "-b:a", "160k", "-af", "loudnorm",
    "-movflags", "+faststart", str(out)
])

caption = str(data["caption"]).strip()
title = str(data.get("title", "Clip del día")).strip()
latest = {
    "date": date_key,
    "title": title,
    "caption": caption,
    "video": f"videos/{filename}",
    "status": "GENERATED_NOT_SCHEDULED",
    "content_type": "AUTHORIZED_CLIPPING",
    "duration_seconds": round(clip_duration, 1),
    "format": "1080x1920",
    "audio": "ORIGINAL_SOURCE_AUDIO",
    "rights": {
        "commercial_use_authorized": True,
        "rights_holder": data["rights_holder"],
        "permission_reference": data["permission_reference"],
        "source_url": data["source_url"]
    }
}
(SITE / "latest.json").write_text(json.dumps(latest, ensure_ascii=False, indent=2), encoding="utf-8")
html = f"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Un Día Mejor — Clipping</title><style>body{{font-family:Arial,sans-serif;background:#101820;color:#fff;margin:0;padding:24px}}main{{max-width:720px;margin:auto}}video{{width:100%;max-height:80vh;background:#000}}a{{color:#e0cb9d}}</style>
<main><h1>Un Día Mejor — Clipping</h1><p>Fragmento autorizado · Audio original</p><video controls playsinline src="{latest['video']}"></video><h2>{title}</h2><p>{caption}</p><small>Material autorizado para uso comercial. Fecha: {date_key}.</small></main></html>"""
(SITE / "index.html").write_text(html, encoding="utf-8")
output = os.environ.get("GITHUB_OUTPUT")
if output:
    with open(output, "a", encoding="utf-8") as f:
        f.write("ready=true\n")
print(f"READY: {out} ({clip_duration:.1f}s), authorized clipping, original audio.")
