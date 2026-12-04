
import subprocess
import shutil
import json
import tempfile
from pathlib import Path


# بررسی نصب FFmpeg
def check_ffmpeg():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError(
            "FFmpeg یا FFprobe نصب نیست یا در PATH قرار ندارد."
        )


# اجرای دستور FFmpeg
def run_command(command):
    subprocess.run(
        command,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )


# بررسی وجود ترک صوتی در فایل
def has_audio(file_path):
    result = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-select_streams", "a:0",
            "-show_entries", "stream=index",
            "-of", "json",
            str(file_path)
        ],
        capture_output=True,
        text=True,
        check=True
    )

    data = json.loads(result.stdout)
    return bool(data.get("streams"))


# ساخت لیست فایل‌ها برای FFmpeg
def create_concat_list(files, list_path):
    with open(list_path, "w", encoding="utf-8") as f:
        for file in files:
            path = str(Path(file).resolve()).replace("\\", "/")
            path = path.replace("'", "'\\''")
            f.write(f"file '{path}'\n")


# ۱. اتصال چند ویدئو پشت سر هم
def merge_videos(
    input_files,
    output_file,
    width=1280,
    height=720,
    fps=30
):
    check_ffmpeg()

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_dir = Path(temp_dir)
        normalized_files = []

        for index, file in enumerate(input_files):
            file = Path(file)

            if not file.exists():
                raise FileNotFoundError(file)

            output = temp_dir / f"video_{index}.mp4"

            video_filter = (
                f"scale={width}:{height}:"
                "force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,"
                f"fps={fps},format=yuv420p"
            )

            command = [
                "ffmpeg", "-y",
                "-i", str(file)
            ]

            if has_audio(file):
                command += [
                    "-map", "0:v:0",
                    "-map", "0:a:0",
                    "-vf", video_filter,
                    "-af", "apad",
                ]
            else:
                command += [
                    "-f", "lavfi",
                    "-i", "anullsrc=r=48000:cl=stereo",
                    "-map", "0:v:0",
                    "-map", "1:a:0",
                    "-vf", video_filter,
                ]

            command += [
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", "22",
                "-pix_fmt", "yuv420p",
                "-c:a", "aac",
                "-b:a", "192k",
                "-ar", "48000",
                "-ac", "2",
                "-shortest",
                str(output)
            ]

            run_command(command)
            normalized_files.append(output)

        list_file = temp_dir / "videos.txt"
        create_concat_list(normalized_files, list_file)

        run_command([
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(list_file),
            "-c", "copy",
            str(output_file)
        ])

    print("Videos merged successfully!")


# ۲. اتصال چند فایل صوتی پشت سر هم
def merge_audio(input_files, output_file):
    check_ffmpeg()

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_dir = Path(temp_dir)
        normalized_files = []

        for index, file in enumerate(input_files):
            file = Path(file)

            if not file.exists():
                raise FileNotFoundError(file)

            output = temp_dir / f"audio_{index}.wav"

            run_command([
                "ffmpeg", "-y",
                "-i", str(file),
                "-vn",
                "-ac", "2",
                "-ar", "48000",
                "-c:a", "pcm_s16le",
                str(output)
            ])

            normalized_files.append(output)

        list_file = temp_dir / "audio.txt"
        create_concat_list(normalized_files, list_file)

        run_command([
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(list_file),
            "-c:a", "libmp3lame",
            "-q:a", "2",
            str(output_file)
        ])

    print("Audio files merged successfully!")


# ۳. میکس ویس و آهنگ روی یکدیگر
def mix_audio(
    input_files,
    output_file,
    volumes=None
):
    check_ffmpeg()

    if not input_files:
        raise ValueError("حداقل یک فایل صوتی لازم است.")

    if volumes is None:
        volumes = [1.0] * len(input_files)

    if len(volumes) != len(input_files):
        raise ValueError("تعداد volumeها باید با تعداد فایل‌ها برابر باشد.")

    command = ["ffmpeg", "-y"]

    for file in input_files:
        if not Path(file).exists():
            raise FileNotFoundError(file)

        command += ["-i", str(file)]

    filters = []

    for i, volume in enumerate(volumes):
        filters.append(
            f"[{i}:a]"
            f"aresample=48000,"
            f"aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"volume={volume}"
            f"[a{i}]"
        )

    audio_inputs = "".join(
        f"[a{i}]" for i in range(len(input_files))
    )

    filters.append(
        f"{audio_inputs}"
        f"amix=inputs={len(input_files)}:"
        "duration=longest:dropout_transition=2,"
        "alimiter=limit=0.95[out]"
    )

    command += [
        "-filter_complex", ";".join(filters),
        "-map", "[out]",
        "-c:a", "libmp3lame",
        "-q:a", "2",
        str(output_file)
    ]

    run_command(command)

    print("Audio mixing completed!")


# ۴. قرار دادن فایل صوتی روی ویدئو
def add_audio_to_video(
    video_file,
    audio_file,
    output_file
):
    check_ffmpeg()

    if not Path(video_file).exists():
        raise FileNotFoundError(video_file)

    if not Path(audio_file).exists():
        raise FileNotFoundError(audio_file)

    run_command([
        "ffmpeg", "-y",
        "-i", str(video_file),
        "-i", str(audio_file),
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-af", "apad",
        "-shortest",
        str(output_file)
    ])

    print("Audio added to video successfully!")


# -----------------------------------
# نمونه استفاده
# -----------------------------------

if __name__ == "__main__":

    # اتصال چند فیلم
    merge_videos(
        ["video1.mkv", "video2.mp4", "video3.avi"],
        "merged_video.mp4"
    )

    # اتصال ویس و آهنگ به صورت پشت سر هم
    merge_audio(
        ["voice.wav", "music.mp3", "audio.m4a"],
        "merged_audio.mp3"
    )

    # میکس ویس و آهنگ همزمان
    mix_audio(
        ["voice.wav", "music.mp3"],
        "mixed_audio.mp3",
        volumes=[1.0, 0.25]
    )

    # قرار دادن صدای جدید روی فیلم
    add_audio_to_video(
        "video.mp4",
        "voice.mp3",
        "final_video.mp4"
    )
