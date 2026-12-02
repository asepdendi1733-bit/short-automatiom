
import os
import re
import sys
import json
import html
import textwrap
import subprocess
import urllib.request
import urllib.parse
import tempfile
from pathlib import Path

OUTPUT = "shorts.mp4"
AUDIO = "podcast.mp3"
BASE_VIDEO = "base_video.mp4"

WIDTH = 1080
HEIGHT = 1920
FPS = 30
DURATION = 55
SCENE_COUNT = 5
SCENE_DURATION = DURATION / SCENE_COUNT

WORK = Path("render_assets")
WORK.mkdir(exist_ok=True)

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REGULAR_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def run(command):
    subprocess.run(command, check=True)


def download_audio(url):
    print("Mengunduh audio podcast...")

    if os.path.exists(AUDIO):
        os.remove(AUDIO)

    cookies = os.getenv("YOUTUBE_COOKIES", "").strip()
    cookie_path = None

    command = [
        sys.executable, "-m", "yt_dlp",
        "--no-warnings",
        "--no-playlist",
        "-f", "bestaudio/best",
        "-x",
        "--audio-format", "mp3",
        "--audio-quality", "5",
        "-o", AUDIO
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

    if not os.path.exists(AUDIO) or os.path.getsize(AUDIO) < 10000:
        raise RuntimeError("Audio gagal diunduh.")

    print("Audio berhasil diunduh.")


def clean_text(value):
    value = html.unescape(str(value or ""))
    value = re.sub(r"<[^>]+>", "", value)
    return re.sub(r"\s+", " ", value).strip()


def commons_image(query, destination):
    print("Mencari gambar:", query[:90])

    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": query[:180],
        "gsrnamespace": 6,
        "gsrlimit": 5,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "iiurlwidth": 1200,
        "format": "json"
    }

    url = (
        "https://commons.wikimedia.org/w/api.php?"
        + urllib.parse.urlencode(params)
    )

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "DocumentaryShortsBot/1.0"}
    )

    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            data = json.loads(response.read().decode("utf-8"))

        pages = data.get("query", {}).get("pages", {})

        for page in pages.values():
            info = page.get("imageinfo", [{}])[0]
            image_url = info.get("thumburl") or info.get("url")

            if not image_url:
                continue

            image_request = urllib.request.Request(
                image_url,
                headers={"User-Agent": "DocumentaryShortsBot/1.0"}
            )

            with urllib.request.urlopen(
                image_request, timeout=35
            ) as response:
                image_data = response.read()

            if len(image_data) < 5000:
                continue

            Path(destination).write_bytes(image_data)

            metadata = info.get("extmetadata", {})

            artist = clean_text(
                metadata.get("Artist", {}).get(
                    "value", "Wikimedia Commons"
                )
            )

            license_name = clean_text(
                metadata.get("LicenseShortName", {}).get(
                    "value", "License not specified"
                )
            )

            return f"Image: {artist} | {license_name}"[:180]

    except Exception as error:
        print("Gambar tidak berhasil diambil:", error)

    return "Visual ilustrasi"


def write_text(filename, content, width=30):
    content = clean_text(content)
    wrapped = "\n".join(textwrap.wrap(content, width=width))
    Path(filename).write_text(wrapped, encoding="utf-8")


def make_scene(index, visual, title, hook):
    image_path = WORK / f"scene_{index}.jpg"
    title_path = WORK / f"title_{index}.txt"
    hook_path = WORK / f"hook_{index}.txt"
    credit_path = WORK / f"credit_{index}.txt"
    output_path = WORK / f"clip_{index}.mp4"

    if image_path.exists():
        image_path.unlink()

    credit = commons_image(visual, str(image_path))

    write_text(title_path, title, 25)
    write_text(hook_path, hook, 28)
    write_text(credit_path, credit, 85)

    if image_path.exists():
        source = [
            "-loop", "1",
            "-framerate", str(FPS),
            "-i", str(image_path)
        ]
    else:
        source = [
            "-f", "lavfi",
            "-i",
            f"color=c=#101827:s={WIDTH}x{HEIGHT}:r={FPS}:d={SCENE_DURATION}"
        ]

    filters = (
        "scale=1200:2133:force_original_aspect_ratio=increase,"
        "crop=1200:2133,"
        "zoompan=z='min(zoom+0.0005,1.08)':"
        "x='iw/2-(iw/zoom/2)':"
        "y='ih/2-(ih/zoom/2)':"
        f"d=1:s={WIDTH}x{HEIGHT}:fps={FPS},"
        f"drawtext=fontfile={FONT}:textfile={title_path}:"
        "fontcolor=white:fontsize=48:line_spacing=12:"
        "x=(w-text_w)/2:y=170:"
        "box=1:boxcolor=0x07111F@0.78:boxborderw=28"
    )

    if index == 1 and hook:
        filters += (
            f",drawtext=fontfile={FONT}:textfile={hook_path}:"
            "fontcolor=0xFDE68A:fontsize=47:line_spacing=14:"
            "x=(w-text_w)/2:y=520:"
            "box=1:boxcolor=0x07111F@0.82:boxborderw=30"
        )

    filters += (
        f",drawtext=fontfile={REGULAR_FONT}:textfile={credit_path}:"
        "fontcolor=white@0.75:fontsize=17:"
        "x=35:y=h-55"
    )

    run([
        "ffmpeg", "-y",
        *source,
        "-vf", filters,
        "-t", str(SCENE_DURATION),
        "-an",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-r", str(FPS),
        str(output_path)
    ])

    print("Adegan", index, "selesai.")
    return output_path


def render_video():
    title = clean_text(
        os.getenv("EPISODE_TITLE", "Podcast Terbaru")
    )

    short_title = clean_text(
        os.getenv("SHORT_TITLE", title)
    )

    hook = clean_text(os.getenv("HOOK", ""))

    try:
        scenes = json.loads(os.getenv("SCENES_JSON", "[]"))
    except json.JSONDecodeError:
        scenes = []

    if not isinstance(scenes, list):
        scenes = []

    if not scenes:
        scenes = [{"visual_description": short_title}]

    while len(scenes) < SCENE_COUNT:
        scenes.append(scenes[-1])

    clips = []

    for index, scene in enumerate(scenes[:SCENE_COUNT], start=1):
        if isinstance(scene, dict):
            visual = clean_text(
                scene.get("visual_description", short_title)
            )
        else:
            visual = short_title

        if not visual:
            visual = short_title

        clips.append(
            make_scene(
                index,
                visual,
                short_title,
                hook if index == 1 else ""
            )
        )

    concat_file = WORK / "clips.txt"

    concat_file.write_text(
        "\n".join(
            f"file '{clip.resolve()}'"
            for clip in clips
        ),
        encoding="utf-8"
    )

    print("Menggabungkan adegan video...")

    run([
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-t", str(DURATION),
        "-c", "copy",
        BASE_VIDEO
    ])

    print("Memasang audio podcast...")

    run([
        "ffmpeg", "-y",
        "-i", BASE_VIDEO,
        "-i", AUDIO,
        "-t", str(DURATION),
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        OUTPUT
    ])

    if not os.path.exists(OUTPUT) or os.path.getsize(OUTPUT) < 100000:
        raise RuntimeError("Video gagal dibuat atau file terlalu kecil.")

    print("VIDEO SHORTS BERHASIL:", OUTPUT)


def main():
    audio_url = os.getenv("AUDIO_URL", "")

    if not audio_url:
        print("AUDIO_URL belum diterima dari GitHub Actions.")
        sys.exit(1)

    if not os.path.exists(FONT):
        print("Font DejaVuSans tidak ditemukan.")
        sys.exit(1)

    try:
        download_audio(audio_url)
        render_video()
        print("PROSES BERHASIL!")

    except Exception as error:
        print("PROSES GAGAL:", error)
        sys.exit(1)


if __name__ == "__main__":
    main()
