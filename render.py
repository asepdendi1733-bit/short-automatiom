
import os
import subprocess
import random
import json

AUDIO_URL = os.environ.get("AUDIO_URL", "")
OUTPUT = "shorts.mp4"
SOURCE = "source.mp4"

WIDTH = 1080
HEIGHT = 1920
FPS = 30
DURATION = 16

def run(cmd):
    subprocess.run(cmd, check=True)

def get_duration():
    result = subprocess.check_output([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "csv=p=0", SOURCE
    ])
    return float(result.decode().strip())

def main():
    if not AUDIO_URL:
        raise ValueError("AUDIO_URL kosong")

    run([
        "yt-dlp", "--no-playlist",
        "-f", "bv*+ba/b",
        "--merge-output-format", "mp4",
        "-o", SOURCE, AUDIO_URL
    ])

    duration = get_duration()
    clip_length = min(DURATION, duration)

    start = random.uniform(
        0, max(0, duration - clip_length)
    )

    run([
        "ffmpeg", "-y",
        "-ss", str(start),
        "-i", SOURCE,
        "-t", str(clip_length),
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
