import os
import sys
import textwrap
import subprocess
from pathlib import Path


OUTPUT = "shorts.mp4"
AUDIO = "podcast.mp3"
TITLE_FILE = "episode_title.txt"
DURATION = 55


def download_audio(url):
    print("Mengunduh audio podcast...")

    subprocess.run([
        "curl",
        "--fail",
        "--location",
        "--retry", "3",
        "--retry-delay", "2",
        "--user-agent", "Mozilla/5.0",
        "--header", "Accept: audio/mpeg,audio/*,*/*",
        "--output", AUDIO,
        url
    ], check=True)

    if not os.path.exists(AUDIO) or os.path.getsize(AUDIO) < 10000:
        raise RuntimeError("File audio gagal diunduh atau terlalu kecil.")

    print("Audio berhasil diunduh.")


def render_video(title):
    print("Membuat video Shorts...")

    title = title.strip() or "Podcast Terbaru"
    wrapped_title = "\n".join(textwrap.wrap(title, width=25))
    Path(TITLE_FILE).write_text(wrapped_title, encoding="utf-8")

    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

    if not os.path.exists(font):
        raise RuntimeError("Font DejaVuSans tidak ditemukan.")

    filter_complex = (
        "[0:a]atrim=duration=55,"
        "asetpts=PTS-STARTPTS,"
        "asplit=2[audio][wavein];"
        "[wavein]showwaves=s=900x260:"
        "mode=cline:rate=30:"
        "colors=0x38BDF8,"
        "format=rgba[wave];"
        "[1:v]drawtext="
        f"fontfile={font}:"
        f"textfile={TITLE_FILE}:"
        "fontcolor=white:"
        "fontsize=54:"
        "line_spacing=18:"
        "x=(w-text_w)/2:"
        "y=500:"
        "box=1:"
        "boxcolor=0x111827@0.85:"
        "boxborderw=36[base];"
        "[base][wave]overlay="
        "(W-w)/2:1050:"
        "shortest=1,"
        "format=yuv420p[v]"
    )

    command = [
        "ffmpeg",
        "-y",
        "-i", AUDIO,
        "-f", "lavfi",
        "-i", "color=c=#0B1020:s=1080x1920:r=30:d=55",
        "-filter_complex", filter_complex,
        "-map", "[v]",
        "-map", "[audio]",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        OUTPUT
    ]

    subprocess.run(command, check=True)

    if not os.path.exists(OUTPUT):
        raise RuntimeError("Video Shorts gagal dibuat.")

    print("SELESAI! Video tersimpan:", OUTPUT)


def main():
    if len(sys.argv) < 3:
        print("Penggunaan: python render.py AUDIO_URL JUDUL")
        sys.exit(1)

    audio_url = sys.argv[1]
    title = sys.argv[2]

    try:
        download_audio(audio_url)
        render_video(title)
        print("PROSES BERHASIL!")
    except Exception as error:
        print("PROSES GAGAL:", error)
        sys.exit(1)


if __name__ == "__main__":
    main()
