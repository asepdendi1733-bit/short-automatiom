import os
import sys
import yt_dlp

def download_video(url, output_name="input_video.mp4"):
    print("--- MEMULAI UNDUH VIDEO ---")
    print(f"URL Sumber: {url}")
    
    # Konfigurasi yt-dlp untuk mengunduh video + audio terbaik, lalu digabung ke MP4
    ydl_opts = {
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'outtmpl': output_name,
        'quiet': False,
        'no_warnings': False,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        print(f"Sukses! Video berhasil diunduh dengan nama: {output_name}")
        return True
    except Exception as e:
        print(f"Eror: Gagal mengunduh video menggunakan yt-dlp!")
        print(f"Detail Eror: {e}")
        return False

def main():
    # URL YouTube Shorts yang tertera di log gambar kamu sebelumnya
    youtube_url = "https://youtube.com" 
    
    # 1. Jalankan proses unduh
    success = download_video(youtube_url)
    
    if not success:
        print("Proses dihentikan karena pengunduhan video gagal.")
        sys.exit(1) # Keluar dengan kode error agar GitHub Actions menandai langkah ini gagal
        
    print("Membaca data klip dari mp4...")
    
    # 2. Letakkan logika pengeditan/rendering video kamu (FFmpeg / MoviePy / dll.) di bawah ini
    # Contoh:
    # os.system(f"ffmpeg -i input_video.mp4 -vf scale=1080:1920 output_shorts.mp4")
    
    print("--- PROSES SELESAI ---")

if __name__ == "__main__":
    main()
