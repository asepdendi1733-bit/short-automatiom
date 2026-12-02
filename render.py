def download_audio(url):
    print("Mengunduh audio podcast...")

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "audio/mpeg,audio/*,*/*"
        }
    )

    with urllib.request.urlopen(req, timeout=120) as response:
        with open("podcast.mp3", "wb") as audio:
            audio.write(response.read())
