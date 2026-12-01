import os
import sys
import json

def download_video(url, filename):
    print(f"Sedang mengunduh video menggunakan yt-dlp: {url}")
    # yt-dlp otomatis melewati blokir YouTube dan mengunduh format MP4 terbaik
    command = f'yt-dlp -f "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]" --merge-output-format mp4 "{url}" -o "{filename}"'
    exit_code = os.system(command)
    if exit_code != 0:
        print("Gagal mengunduh video menggunakan yt-dlp!")
        sys.exit(1)
