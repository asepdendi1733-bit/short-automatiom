
import os
import sys
import subprocess
import tempfile
from pathlib import Path

OUTPUT = "shorts.mp4"
SOURCE = "source_video.mp4"
DURATION = 55
WIDTH = 1080
HEIGHT = 1920
FPS = 30


def run(command):
    subprocess.run(command, check=True)


def download_video(url):
    print("Mengunduh video asli YouTube...")

    if not url:
        raise RuntimeError("URL video kosong.")

    cookies = os.getenv("YOUTUBE_COOKIES", "").strip()
    cookie_path = None

    command = [
        sys.executable, "-m", "yt_dlp",
        "--no-warnings",
        "--no-playlist",
        "--merge-output-format", "mp4",
        "-f", "bv*[height<=1920]+ba/b[height<=1920]/b",
        "-o", SOURCE
    ]

    try:
        if cookies:
            with tempfile.NamedTemporaryFile(
                mode="w",
                suffix=".txt",
                encoding="utf-8",
                delete=False
            ) as cookie_file:
                cookie_file.write(cookies)
                cookie_path = cookie_file.name

            command.extend(["--cookies", cookie_path])

        command.append(url)
        run(command)

    finally:
        if cookie_path and os.path.exists(cookie_path):
            os.remove(cookie_path)

    if not os.path.exists(SOURCE):
        raise RuntimeError("Video asli gagal diunduh.")

    if os.path.getsize(SOURCE) < 100000:
        raise RuntimeError("File video terlalu kecil.")


def render_video():
    print("Membuat video Shorts vertikal tanpa tulisan...")

    video_filter = (
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={WIDTH}:{HEIGHT},"
        f"fps={FPS},"
        "setsar=1"
    )

    run([
        "ffmpeg", "-y",
        "-i", SOURCE,
        "-t", str(DURATION),
        "-map", "0:v:0",
        "-map", "0:a:0?",
        "-vf", video_filter,
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        "-shortest",
        "-movflags", "+faststart",
        OUTPUT
    ])

    if not os.path.exists(OUTPUT):
        raise RuntimeError("Video Shorts tidak berhasil dibuat.")

    if os.path.getsize(OUTPUT) < 100000:
        raise RuntimeError("Hasil video terlalu kecil.")

    print("VIDEO SHORTS BERHASIL:", OUTPUT)


def main():
    video_url = os.getenv("AUDIO_URL", "").strip()

    try:
        download_video(video_url)
        render_video()
        print("PROSES BERHASIL!")

    except Exception as error:
        print("PROSES GAGAL:", error)
        sys.exit(1)


if __name__ == "__main__":
    main()
