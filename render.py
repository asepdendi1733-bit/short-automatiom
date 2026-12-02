
import os
import re
import sys
import json
import html
import textwrap
import subprocess
import urllib.request
import urllib.parse
from pathlib import Path

OUTPUT = "shorts.mp4"
AUDIO = "podcast.mp3"
BASE_VIDEO = "base_video.mp4"
SUBTITLE_AUDIO = "subtitle_audio.wav"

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

    run([
        "curl", "--fail", "--location",
        "--retry", "3",
        "--retry-delay", "2",
        "--user-agent", "Mozilla/5.0",
        "--header", "Accept: audio/mpeg,audio/*,*/*",
        "--output", AUDIO,
        url
    ])

    if not os.path.exists(AUDIO) or os.path.getsize(AUDIO) < 10000:
        raise RuntimeError("Audio gagal diunduh atau file terlalu kecil.")

    print("Audio berhasil diunduh.")


def clean_text(value):
    value = html.unescape(str(value or ""))
    value = re.sub(r"<[^>]+>", "", value)
    return re.sub(r"\s+", " ", value).strip()


def srt_timestamp(seconds):
    milliseconds = int(seconds * 1000)

    hours = milliseconds // 3600000
    minutes = (milliseconds % 3600000) // 60000
    seconds_part = (milliseconds % 60000) // 1000
    millis = milliseconds % 1000

    return (
        f"{hours:02}:{minutes:02}:"
        f"{seconds_part:02},{millis:03}"
    )


def create_subtitles():
    from faster_whisper import WhisperModel

    print("Menyiapkan audio untuk transkripsi...")

    run([
        "ffmpeg", "-y",
        "-i", AUDIO,
        "-t", str(DURATION),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        SUBTITLE_AUDIO
    ])

    print("Memuat Faster-Whisper...")

    model = WhisperModel(
        "small",
        device="cpu",
        compute_type="int8"
    )

    print("Mengenali ucapan dalam audio...")

    segments, info = model.transcribe(
        SUBTITLE_AUDIO,
        beam_size=5,
        word_timestamps=True,
        vad_filter=True
    )

    print("Bahasa audio terdeteksi:", info.language)

    words = []

    for segment in segments:
        if not segment.words:
            continue

        for word in segment.words:
            if word.start >= DURATION:
                break

            if word.end > DURATION:
                continue

            words.append(word)

    chunks = []
    current = []

    for word in words:
        current.append(word)

        phrase = " ".join(
            item.word.strip() for item in current
        ).strip()

        last_word = word.word.strip()

        should_break = (
            len(current) >= 5
            or len(phrase) >= 34
            or bool(re.search(r"[.!?]$", last_word))
        )

        if should_break:
            chunks.append(current)
            current = []

    if current:
        chunks.append(current)

    subtitle_entries = []

    for index, chunk in enumerate(chunks, start=1):
        text = " ".join(
            item.word.strip() for item in chunk
        ).strip()

        start = max(0, chunk[0].start)
        end = min(DURATION, chunk[-1].end)

        if text and end > start:
            subtitle_entries.append(
                f"{index}\n"
                f"{srt_timestamp(start)} --> "
                f"{srt_timestamp(end)}\n"
                f"{text}\n"
            )

    subtitle_path = WORK / "subtitles.srt"

    subtitle_path.write_text(
        "\n".join(subtitle_entries),
        encoding="utf-8"
    )

    print(
        "Subtitle berhasil dibuat:",
        len(subtitle_entries),
        "bagian"
    )

    if not subtitle_entries:
        raise RuntimeError(
            "Tidak ada ucapan yang berhasil dikenali dalam audio."
        )

    return subtitle_path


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
            data = json.loads(
                response.read().decode("utf-8")
            )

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
                image_request,
                timeout=35
            ) as response:
                image_data = response.read()

            if len(image_data) < 5000:
                continue

            Path(destination).write_bytes(image_data)

            metadata = info.get("extmetadata", {})

            artist = clean_text(
                metadata.get(
                    "Artist", {}
                ).get("value", "Wikimedia Commons")
            )

            license_name = clean_text(
                metadata.get(
                    "LicenseShortName", {}
                ).get("value", "License not specified")
            )

            return f"Image: {artist} | {license_name}"[:180]

    except Exception as error:
        print("Gambar tidak berhasil diambil:", error)

    return "Visual ilustrasi"


def write_text(filename, content, width=30):
    content = clean_text(content)

    wrapped = "\n".join(
        textwrap.wrap(content, width=width)
    )

    Path(filename).write_text(
        wrapped,
        encoding="utf-8"
    )


def make_scene(index, visual, narration, title, hook):
    image_path = WORK / f"scene_{index}.jpg"
    title_path = WORK / f"title_{index}.txt"
    hook_path = WORK / f"hook_{index}.txt"
    credit_path = WORK / f"credit_{index}.txt"
    output_path = WORK / f"clip_{index}.mp4"

    credit = commons_image(
        visual,
        str(image_path)
    )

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

    command = [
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
    ]

    run(command)

    print("Adegan", index, "selesai.")

    return output_path


def render_video():
    title = clean_text(
        os.getenv("EPISODE_TITLE", "Podcast Terbaru")
    )

    short_title = clean_text(
        os.getenv("SHORT_TITLE", title)
    )

    hook = clean_text(
        os.getenv("HOOK", "")
    )

    try:
        scenes = json.loads(
            os.getenv("SCENES_JSON", "[]")
        )
    except json.JSONDecodeError:
        scenes = []

    if not isinstance(scenes, list):
        scenes = []

    if not scenes:
        scenes = [{
            "visual_description": short_title,
            "narration": hook or short_title
        }]

    while len(scenes) < SCENE_COUNT:
        scenes.append(scenes[-1])

    print("Membuat subtitle sinkron...")
    subtitle_path = create_subtitles()

    clips = []

    for index, scene in enumerate(
        scenes[:SCENE_COUNT],
        start=1
    ):
        if isinstance(scene, dict):
            visual = clean_text(
                scene.get(
                    "visual_description",
                    short_title
                )
            )

            narration = clean_text(
                scene.get(
                    "narration",
                    short_title
                )
            )
        else:
            visual = short_title
            narration = clean_text(scene)

        if not visual:
            visual = short_title

        if not narration:
            narration = short_title

        clip = make_scene(
            index,
            visual,
            narration,
            short_title,
            hook if index == 1 else ""
        )

        clips.append(clip)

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

    print("Memasang subtitle dan audio...")

    subtitle_style = (
        "FontName=DejaVu Sans,"
        "FontSize=48,"
        "Bold=1,"
        "PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00101010,"
        "BackColour=&H9907111F,"
        "BorderStyle=3,"
        "Outline=12,"
        "Shadow=0,"
        "Alignment=2,"
        "MarginL=90,"
        "MarginR=90,"
        "MarginV=190"
    )

    subtitle_filter = (
        f"subtitles={subtitle_path.resolve()}:"
        f"force_style='{subtitle_style}'"
    )

    run([
        "ffmpeg", "-y",
        "-i", BASE_VIDEO,
        "-i", AUDIO,
        "-vf", subtitle_filter,
        "-t", str(DURATION),
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        OUTPUT
    ])

    if (
        not os.path.exists(OUTPUT)
        or os.path.getsize(OUTPUT) < 100000
    ):
        raise RuntimeError(
            "Video gagal dibuat atau file terlalu kecil."
        )

    print("VIDEO SHORTS BERHASIL:", OUTPUT)


def main():
    audio_url = os.getenv("AUDIO_URL", "")

    if not audio_url:
        print(
            "AUDIO_URL belum diterima dari GitHub Actions."
        )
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
