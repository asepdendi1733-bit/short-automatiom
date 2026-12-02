import os
import sys
import yt_dlp

def download_video(url, output_name="input_video.mp4"):
    print("--- MEMULAI UNDUH VIDEO ---")
    print(f"URL Sumber: {url}")

    ydl_opts = {
        'format': 'best[ext=mp4]/best',
        'outtmpl': output_name,
        'merge_output_format': 'mp4',
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        print("Sukses! Video berhasil diunduh.")
        return True
    except Exception as e:
        print(f"Gagal mengunduh: {e}")
        return False

def main():
    if len(sys.argv) < 2:
        print("ERROR: URL video tidak ditemukan!")
        sys.exit(1)

    youtube_url = sys.argv[1]

    success = download_video(youtube_url)

    if not success:
        sys.exit(1)

    print("Membaca data klip dari mp4...")
    print("--- PROSES SELESAI ---")

if __name__ == "__main__":
    main()

