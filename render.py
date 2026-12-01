import os
import subprocess

def render_video(input_file, output_file):
    command = [
        "ffmpeg", "-y",
        "-i", input_file,
        "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        output_file
    ]
    subprocess.run(command, check=True)

if __name__ == "__main__":
    print("Mesin render Shorts siap digunakan")
