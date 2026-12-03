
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

MUSIC_DIR = Path("music")


def run(command):
    subprocess.run(command, check=True)


def download_video(url):
    print("Mengunduh video sumber...")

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
            ) as f:
                f.write(cookies)
                cookie_path = f.name

            command.extend(["--cookies", cookie_path])

        command.append(url)
        run(command)

    finally:
        if cookie_path and os.path.exists(cookie_path):
            os.remove(cookie_path)

    if not os.path.exists(SOURCE):
        raise RuntimeError("Video sumber tidak ditemukan.")


def select_music():
    mood = os.getenv("MUSIC_MOOD", "cinematic").lower()

    if any(x in mood for x in ["motivation", "inspirational", "success"]):
        filename = "inspirational.mp3"
    elif any(x in mood for x in ["mystery", "suspense", "thriller"]):
        filename = "suspense.mp3"
    elif any(x in mood for x in ["education", "calm", "ambient"]):
        filename = "ambient.mp3"
    elif any(x in mood for x in ["dramatic", "surprise", "action"]):
        filename = "dramatic.mp3"
    else:
        filename = "cinematic.mp3"

    music_path = MUSIC_DIR / filename

    if not music_path.exists():
        print("Musik tidak ditemukan:", music_path)
        return None

    print("Musik terpilih:", filename)
    return str(music_path)


def has_audio():
    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "a",
            "-show_entries", "stream=codec_type",
            "-of", "csv=p=0",
            SOURCE
        ],
        capture_output=True,
        text=True
    )
    return bool(result.stdout.strip())


def render_video():
    print("Merender video cinematic...")

    video_filter = (
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={WIDTH}:{HEIGHT},"
        f"fps={FPS},"
        "eq=contrast=1.08:saturation=1.16:brightness=0.01,"
        "unsharp=5:5:0.6:3:3:0.2,"
        "vignette=PI/5,"
        f"zoompan=z='min(1+0.0005*on,1.04)':"
        "x='iw/2-(iw/zoom/2)':"
        "y='ih/2-(ih/zoom/2)':"
        f"d=1:s={WIDTH}x{HEIGHT}:fps={FPS},"
        "setsar=1"
    )

    music_path = select_music()

    command = [
        "ffmpeg", "-y",
        "-i", SOURCE
    ]

    if music_path:
        command.extend([
            "-stream_loop", "-1",
            "-i", music_path
        ])

    command.extend([
        "-t", str(DURATION),
        "-map", "0:v:0",
        "-vf", video_filter,
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
    ])

    if music_path and has_audio():
        command.extend([
            "-filter_complex",
            "[0:a]volume=1.0[original];"
            "[1:a]volume=0.16[music];"
            "[original][music]amix=inputs=2:"
            "duration=first:dropout_transition=2,"
            "alimiter=limit=0.95[aout]",
            "-map", "[aout]"
        ])
    elif music_path:
        command.extend([
            "-filter_complex",
            "[1:a]volume=0.20[aout]",
            "-map", "[aout]"
        ])
    else:
        command.extend([
            "-map", "0:a:0?"
        ])

    command.extend([
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "44100",
        "-shortest",
        "-movflags", "+faststart",
        OUTPUT
    ])

    run(command)

    if not os.path.exists(OUTPUT):
        raise RuntimeError("Hasil video tidak ditemukan.")

    print("VIDEO CINEMATIC BERHASIL:", OUTPUT)


def main():
    video_url = (
        sys.argv[1].strip()
        if len(sys.argv) > 1
        else os.getenv("AUDIO_URL", "").strip()
    )

    try:
        download_video(video_url)
        render_video()
        print("PROSES BERHASIL!")

    except Exception as error:
        print("PROSES GAGAL:", error)
        sys.exit(1)


if __name__ == "__main__":
    main()
