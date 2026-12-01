
import os
import json
import subprocess
import urllib.request
from pathlib import Path

VIDEO_URL = os.environ.get("VIDEO_URL")
CLIPS_JSON = os.environ.get("CLIPS_JSON")

OUTPUT_DIR = Path("shorts_output")
OUTPUT_DIR.mkdir(exist_ok=True)

def download_video(url, filename):
    print("Mengunduh video sumber...", flush=True)
    urllib.request.urlretrieve(url, filename)
    print("Download selesai.", flush=True)

def render_video(input_file, clip, output_file):
    start = float(clip["start_seconds"])
    end = float(clip["end_seconds"])
    duration = end - start

    if duration <= 0:
        raise ValueError("Durasi klip tidak valid")

    command = [
        "ffmpeg", "-y",
        "-hide_banner",
        "-loglevel", "error",
        "-err_detect", "ignore_err",
        "-ss", str(start),
        "-i", str(input_file),
        "-t", str(duration),
        "-map", "0:v:0",
        "-map", "0:a:0?",
        "-vf",
        "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "26",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(output_file)
    ]

    print(f"Mulai render: {output_file}", flush=True)
    subprocess.run(command, check=True, timeout=300)
    print(f"Berhasil membuat: {output_file}", flush=True)

def main():
    if not VIDEO_URL or not CLIPS_JSON:
        raise ValueError("VIDEO_URL atau CLIPS_JSON belum dikirim")

    clips = json.loads(CLIPS_JSON)[:2]

    if not clips:
        raise ValueError("Tidak ada data klip")

    input_file = Path("source_video.mpeg")
    download_video(VIDEO_URL, input_file)

    for index, clip in enumerate(clips, start=1):
        output_file = OUTPUT_DIR / f"short_{index}.mp4"
        render_video(input_file, clip, output_file)

    print("Semua proses render selesai.", flush=True)

if __name__ == "__main__":
    main()
