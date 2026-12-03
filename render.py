
import os
import random
import subprocess
import json
import glob

AUDIO_URL = os.environ.get("AUDIO_URL", "")
OUTPUT = "shorts.mp4"
SOURCE = "source.mp4"

WIDTH = 1080
HEIGHT = 1920
FPS = 30
DURATION = 16

def run(cmd):
    subprocess.run(cmd, check=True)

def probe_duration(filename):
    result = subprocess.check_output([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        filename
    ])
    return float(result.decode().strip())

def main():
    if not AUDIO_URL:
        raise ValueError("AUDIO_URL belum diisi")

    print("Mengunduh video sumber...")

    run([
        "yt-dlp",
        "--no-playlist",
        "-f", "bv*+ba/b",
        "--merge-output-format", "mp4",
        "-o", SOURCE,
        AUDIO_URL
    ])

    duration = probe_duration(SOURCE)
    print(f"Durasi sumber: {duration:.2f} detik")

    if duration <= 1:
        raise ValueError("Video sumber terlalu pendek")

    clip_duration = min(DURATION, duration)

    max_start = max(0, duration - clip_duration)
    start = random.uniform(0, max_start) if max_start > 0 else 0

    print(f"Memilih potongan mulai detik {start:.2f}")

    run([
        "ffmpeg", "-y",
        "-ss", str(start),
        "-i", SOURCE,
        "-t", str(clip_duration),
        "-vf",
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={WIDTH}:{HEIGHT},fps={FPS}",
        "-map", "0:v:0",
        "-map", "0:a?",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        OUTPUT
    ])

    print("VIDEO BERHASIL:", OUTPUT)

if __name__ == "__main__":
    main()
