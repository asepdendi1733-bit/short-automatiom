import os
import sys
import json

def download_video(url, filename):
    print("--- MEMULAI UNDUH VIDEO ---")
    print(f"URL Sumber: {url}")
    # Menggunakan yt-dlp agar aman dari blokir YouTube
    command = f'yt-dlp -f "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]" --merge-output-format mp4 "{url}" -o "{filename}"'
    exit_code = os.system(command)
    if exit_code != 0:
        print("Eror: Gagal mengunduh video menggunakan yt-dlp!")
        sys.exit(1)
    print("Selesai: Video induk berhasil diunduh.\n")

def cut_and_crop_video(input_file, start, end, output_file):
    print("--- MEMULAI PEMOTONGAN VIDEO (9:16 VERTIKAL) ---")
    duration = end - start
    print(f"Memotong durasi: Detik {start} hingga {end} (Total: {duration} detik)")
    
    # Filter FFmpeg otomatis memotong tengah layar (crop) menjadi 9:16 portrait instan
    ffmpeg_cmd = (
        f'ffmpeg -y -ss {start} -t {duration} -i "{input_file}" '
        f'-vf "crop=ih*9/16:ih:(in_w-out_w)/2:0,scale=1080:1920" '
        f'-c:v libx264 -crf 23 -preset fast -c:a aac -b:a 128k "{output_file}"'
    )
    
    print("Menjalankan perintah FFmpeg...")
    exit_code = os.system(ffmpeg_cmd)
    if exit_code != 0:
        print("Eror: FFmpeg gagal memotong video!")
        sys.exit(1)
    print(f"Selesai: File video Shorts berhasil dibuat -> {output_file}\n")

def save_title_to_txt(title, description, clip_id):
    txt_filename = f"shorts_clip_{clip_id}.txt"
    print(f"Menyimpan teks judul ke -> {txt_filename}")
    with open(txt_filename, "w", encoding="utf-8") as f:
        f.write(f"JUDUL SHORTS:\n{title}\n\nDESKRIPSI:\n{description}")

def main():
    video_url = os.environ.get("VIDEO_URL")
    clips_json_raw = os.environ.get("CLIPS_JSON")
    
    if not video_url or not clips_json_raw:
        print("Eror: Parameter VIDEO_URL atau CLIPS_JSON tidak ditemukan!")
        sys.exit(1)
        
    print("Membaca data klip dari n8n...")
    try:
        clips_data = json.loads(clips_json_raw)
    except Exception as e:
        print(f"Eror parsing JSON: {e}")
        sys.exit(1)
        
    input_video = "downloaded_source.mp4"
    
    # Download aman
    download_video(video_url, input_video)
    
    print(f"Ditemukan {len(clips_data)} ide klip untuk diproses.\n")
    for clip in clips_data:
        clip_id = clip.get("clip_number", 1)
        start = int(clip.get("start_seconds", 0))
        end = int(clip.get("end_seconds", 0))
        title = clip.get("viral_title", "Tanpa Judul")
        description = clip.get("viral_description", "")
        
        output_video = f"shorts_clip_{clip_id}.mp4"
        
        # Potong video 9:16
        cut_and_crop_video(input_video, start, end, output_video)
        
        # Simpan teks judul
        save_title_to_txt(title, description, clip_id)
        
    print("--- SELURUH PROSES AI CLIPPER SELESAI DENGAN SUKSES ---")

if __name__ == "__main__":
    main()
