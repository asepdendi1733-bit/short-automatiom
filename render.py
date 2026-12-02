import os
import sys
import subprocess
import urllib.request
from PIL import Image, ImageDraw, ImageFont
from faster_whisper import WhisperModel

W, H = 1080, 1920

def run(cmd):
    subprocess.run(cmd, check=True)

def download_audio(url):
    print("Mengunduh audio podcast...")
    urllib.request.urlretrieve(url, "podcast.mp3")

def create_background(title):
    img = Image.new("RGB", (W, H), (8, 15, 35))
    draw = ImageDraw.Draw(img)

    for y in range(H):
        color = (
            8 + int(y / H * 12),
            15 + int(y / H * 15),
            35 + int(y / H * 35)
        )
        draw.line((0, y, W, y), fill=color)

    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 65
        )
    except:
        font = ImageFont.load_default()

    words = title.split()
    lines = []
    line = ""

    for word in words:
        test = (line + " " + word).strip()
        if draw.textbbox((0, 0), test, font=font)[2] > 850:
            lines.append(line)
            line = word
        else:
            line = test

    if line:
        lines.append(line)

    y = 500
    for line in lines[:7]:
        draw.text((100, y), line, font=font, fill="white")
        y += 95

    img.save("background.png")

def create_subtitles():
    print("Membuat subtitle otomatis...")
    model = WhisperModel("base", device="cpu", compute_type="int8")
    segments, info = model.transcribe("podcast.mp3", vad_filter=True)

    with open("subtitles.srt", "w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, 1):
            def stamp(t):
                ms = int((t % 1) * 1000)
                s = int(t) % 60
                m = (int(t) // 60) % 60
                h = int(t) // 3600
                return f"{h:02}:{m:02}:{s:02},{ms:03}"

            f.write(
                f"{i}\n{stamp(seg.start)} --> {stamp(seg.end)}\n"
                f"{seg.text.strip()}\n\n"
            )

def render_video():
    print("Merender video Shorts...")

    run([
        "ffmpeg", "-y",
        "-loop", "1", "-i", "background.png",
        "-i", "podcast.mp3",
        "-filter_complex",
        "[1:a]showwaves=s=900x220:mode=cline:colors=0x00D9FF,"
        "format=rgba[wave];"
        "[0:v][wave]overlay=90:1250,"
        "subtitles=subtitles.srt:force_style="
        "'FontName=DejaVu Sans,FontSize=18,"
        "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
        "BorderStyle=1,Outline=3,Alignment=2,MarginV=260'[v]",
        "-map", "[v]", "-map", "1:a",
        "-c:v", "libx264", "-preset", "ultrafast",
        "-tune", "stillimage", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        "shorts.mp4"
    ])

def main():
    if len(sys.argv) < 3:
        print("ERROR: audio URL dan judul diperlukan")
        sys.exit(1)

    audio_url = sys.argv[1]
    title = sys.argv[2]

    download_audio(audio_url)
    create_background(title)
    create_subtitles()
    render_video()

    print("BERHASIL: shorts.mp4 siap diunduh!")

if __name__ == "__main__":
    main()
